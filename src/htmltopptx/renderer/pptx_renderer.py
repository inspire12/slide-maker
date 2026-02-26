"""IR to PPTX renderer with template support."""

from __future__ import annotations

import logging
from pathlib import Path

from pptx import Presentation as PptxPresentation
from pptx.util import Inches, Pt, Emu

from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ImageElement,
    ListElement,
    ParagraphElement,
    Presentation,
    Slide,
    TableElement,
)
from htmltopptx.config import ThemeConfig
from htmltopptx.utils.color import parse_color
from htmltopptx.renderer.handlers.text import render_heading, render_paragraph
from htmltopptx.renderer.handlers.code import render_code_block
from htmltopptx.renderer.handlers.image import render_image
from htmltopptx.renderer.handlers.table import render_table
from htmltopptx.renderer.handlers.list import render_list

logger = logging.getLogger(__name__)


def render_presentation(
    presentation: Presentation,
    theme: ThemeConfig,
    output_path: Path,
    base_dir: Path | None = None,
) -> Path:
    """Render a Presentation IR to a PPTX file.

    Args:
        presentation: The IR to render.
        theme: Theme configuration.
        output_path: Path for the output .pptx file.
        base_dir: Base directory for resolving relative image paths.

    Returns:
        Path to the generated PPTX file.
    """
    # Create or load PPTX
    template_path = theme.template_path
    if template_path and Path(template_path).exists():
        logger.info(f"Using template: {template_path}")
        pptx = PptxPresentation(template_path)
        # Remove existing slides from template (keep layouts only)
        while len(pptx.slides) > 0:
            rId = pptx.slides._sldIdLst[0].rId
            pptx.part.drop_rel(rId)
            del pptx.slides._sldIdLst[0]
    else:
        pptx = PptxPresentation()

    # Set slide dimensions
    pptx.slide_width = Inches(theme.layout.slide_width)
    pptx.slide_height = Inches(theme.layout.slide_height)

    # Render each slide
    for slide_ir in presentation.slides:
        _render_slide(pptx, slide_ir, theme, base_dir)

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pptx.save(str(output_path))
    logger.info(f"Saved PPTX: {output_path}")
    return output_path


def _find_layout(pptx: PptxPresentation, layout_name: str | None):
    """Find a slide layout by name, fallback to blank."""
    if layout_name:
        for layout in pptx.slide_layouts:
            if layout.name.lower() == layout_name.lower():
                return layout

    # Try to find "Blank" layout
    for layout in pptx.slide_layouts:
        if "blank" in layout.name.lower():
            return layout

    # Fallback to last layout (usually most plain)
    return pptx.slide_layouts[-1]


def _render_slide(
    pptx: PptxPresentation,
    slide_ir: Slide,
    theme: ThemeConfig,
    base_dir: Path | None,
) -> None:
    """Render a single slide IR onto the PPTX."""
    layout = _find_layout(pptx, slide_ir.layout)
    pptx_slide = pptx.slides.add_slide(layout)

    # Remove placeholder shapes from the layout (we render our own)
    for ph in list(pptx_slide.placeholders):
        sp = ph._element
        sp.getparent().remove(sp)

    # Background color
    if slide_ir.background:
        bg = pptx_slide.background
        fill = bg.fill
        fill.solid()
        bg_color = parse_color(slide_ir.background)
        if bg_color:
            fill.fore_color.rgb = bg_color

    # Render elements sequentially, tracking vertical position
    top = theme.layout.margin_top

    for element in slide_ir.elements:
        if isinstance(element, HeadingElement):
            top = render_heading(pptx_slide, element, theme, top)
        elif isinstance(element, ParagraphElement):
            top = render_paragraph(pptx_slide, element, theme, top)
        elif isinstance(element, CodeBlockElement):
            top = render_code_block(pptx_slide, element, theme, top)
        elif isinstance(element, ImageElement):
            top = render_image(pptx_slide, element, theme, top, base_dir)
        elif isinstance(element, TableElement):
            top = render_table(pptx_slide, element, theme, top)
        elif isinstance(element, ListElement):
            top = render_list(pptx_slide, element, theme, top)
        else:
            logger.warning(f"Unknown element type: {type(element).__name__}")

    # Speaker notes
    if slide_ir.notes:
        notes_slide = pptx_slide.notes_slide
        notes_tf = notes_slide.notes_text_frame
        notes_tf.text = slide_ir.notes
