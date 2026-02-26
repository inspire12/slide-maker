"""CLI entry point for htmltopptx."""

from __future__ import annotations

import logging
from pathlib import Path

import click

from htmltopptx.config import load_theme
from htmltopptx.design_guide.ppt_importer import import_template_to_preset
from htmltopptx.parser.html_parser import apply_overrides, load_overrides
from htmltopptx.parser.markdown_parser import parse_markdown
from htmltopptx.renderer.html_renderer import render_preview_html
from htmltopptx.renderer.pptx_renderer import render_presentation


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
def main(verbose: bool) -> None:
    """HTML to PPTX lecture slide platform."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


@main.command()
@click.argument("source", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Output PPTX path")
@click.option("--theme", "-t", default="default", help="Theme name (default/dark/corporate)")
@click.option("--theme-file", type=click.Path(exists=True, path_type=Path), default=None,
              help="Custom theme.json file")
@click.option("--template", type=click.Path(exists=True, path_type=Path), default=None,
              help="PPTX template file to use as base")
@click.option("--preview", "-p", is_flag=True, help="Also generate HTML preview")
def build(
    source: Path,
    output: Path | None,
    theme: str,
    theme_file: Path | None,
    template: Path | None,
    preview: bool,
) -> None:
    """Build PPTX from a Markdown file or lecture directory.

    SOURCE can be a .md file or a lecture directory containing slides.md.
    """
    # Resolve source
    if source.is_dir():
        md_file = source / "slides.md"
        base_dir = source
        overrides_dir = source / "overrides"
        if not md_file.exists():
            raise click.ClickException(f"No slides.md found in {source}")
    else:
        md_file = source
        base_dir = source.parent
        overrides_dir = base_dir / "overrides"

    # Auto-detect theme file
    if theme_file is None:
        candidate = base_dir / "theme.json"
        if candidate.exists():
            theme_file = candidate

    # Load theme
    theme_config = load_theme(
        theme_name=theme,
        theme_file=theme_file,
        template_path=str(template) if template else None,
    )

    # Parse markdown
    md_content = md_file.read_text(encoding="utf-8")
    presentation = parse_markdown(md_content, base_dir)

    # Use frontmatter template if not overridden by CLI
    if not template and presentation.meta.template:
        tmpl_path = base_dir / presentation.meta.template
        if tmpl_path.exists():
            theme_config.template_path = str(tmpl_path)

    # Apply overrides
    if overrides_dir.exists():
        overrides = load_overrides(overrides_dir)
        if overrides:
            presentation.slides = apply_overrides(presentation.slides, overrides)
            click.echo(f"Applied {len(overrides)} override(s)")

    # Determine output path
    if output is None:
        if source.is_dir():
            output = source / "output" / f"{source.name}.pptx"
        else:
            output = source.with_suffix(".pptx")

    # Render PPTX
    render_presentation(presentation, theme_config, output, base_dir)
    click.echo(f"Generated: {output}")

    # Optional HTML preview
    if preview:
        preview_path = output.with_suffix(".html")
        html = render_preview_html(presentation, theme_config)
        preview_path.write_text(html, encoding="utf-8")
        click.echo(f"Preview: {preview_path}")


@main.command()
@click.argument("lecture_dir", type=click.Path(exists=True, path_type=Path))
@click.option("--slide", "-s", type=int, required=True,
              help="Slide number to extract as override")
def override(lecture_dir: Path, slide: int) -> None:
    """Extract a slide as HTML override for manual editing.

    Generates overrides/slide-{N}.html from the current Markdown content
    so you can edit it manually.
    """
    md_file = lecture_dir / "slides.md"
    if not md_file.exists():
        raise click.ClickException(f"No slides.md found in {lecture_dir}")

    from htmltopptx.renderer.html_renderer import render_slide_html

    md_content = md_file.read_text(encoding="utf-8")
    presentation = parse_markdown(md_content, lecture_dir)
    theme_config = load_theme()

    # Find slide
    slide_id = f"slide-{slide:02d}"
    target = None
    for s in presentation.slides:
        if s.id == slide_id:
            target = s
            break

    if target is None:
        raise click.ClickException(
            f"Slide {slide} not found (total: {len(presentation.slides)})"
        )

    # Render to HTML
    html = render_slide_html(target, theme_config)

    # Save override
    overrides_dir = lecture_dir / "overrides"
    overrides_dir.mkdir(exist_ok=True)
    override_path = overrides_dir / f"{slide_id}.html"
    override_path.write_text(html, encoding="utf-8")
    click.echo(f"Override created: {override_path}")
    click.echo("Edit this file and run 'htmltopptx build' to use it.")


@main.command()
@click.argument("source", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Output HTML path")
@click.option("--theme", "-t", default="default", help="Theme name")
@click.option("--theme-file", type=click.Path(exists=True, path_type=Path), default=None)
def preview(
    source: Path,
    output: Path | None,
    theme: str,
    theme_file: Path | None,
) -> None:
    """Generate HTML preview from Markdown."""
    if source.is_dir():
        md_file = source / "slides.md"
        base_dir = source
    else:
        md_file = source
        base_dir = source.parent

    if theme_file is None:
        candidate = base_dir / "theme.json"
        if candidate.exists():
            theme_file = candidate

    theme_config = load_theme(theme_name=theme, theme_file=theme_file)

    md_content = md_file.read_text(encoding="utf-8")
    presentation = parse_markdown(md_content, base_dir)

    # Apply overrides
    overrides_dir = base_dir / "overrides"
    if overrides_dir.exists():
        overrides = load_overrides(overrides_dir)
        if overrides:
            presentation.slides = apply_overrides(presentation.slides, overrides)

    html = render_preview_html(presentation, theme_config)

    if output is None:
        if source.is_dir():
            output = source / "output" / "preview.html"
        else:
            output = source.with_suffix(".html")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    click.echo(f"Preview: {output}")


@main.command("template-import")
@click.argument("template_path", type=click.Path(exists=True, path_type=Path))
@click.option("--name", "-n", default=None, help="Preset name (default: template filename)")
@click.option(
    "--output-dir",
    "-o",
    type=click.Path(path_type=Path),
    default=Path("presets"),
    help="Directory to write imported presets",
)
def template_import(template_path: Path, name: str | None, output_dir: Path) -> None:
    """Import a PPTX template into preset JSON + assets."""
    preset_name = name or template_path.stem
    output_path = import_template_to_preset(
        template_path=template_path,
        presets_root=output_dir,
        name=preset_name,
    )
    click.echo(f"Preset generated: {output_path}")


if __name__ == "__main__":
    main()
