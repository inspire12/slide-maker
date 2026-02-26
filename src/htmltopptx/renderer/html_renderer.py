"""IR to HTML preview renderer."""

from __future__ import annotations

from html import escape
from pathlib import Path

from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ImageElement,
    ListElement,
    ListItem,
    ParagraphElement,
    Presentation,
    Slide,
    TableElement,
    TextRun,
)
from htmltopptx.config import ThemeConfig


def _render_runs(runs: list[TextRun]) -> str:
    """Render TextRuns to HTML."""
    parts = []
    for run in runs:
        text = escape(run.text)
        if run.code:
            text = f"<code>{text}</code>"
        if run.bold:
            text = f"<strong>{text}</strong>"
        if run.italic:
            text = f"<em>{text}</em>"
        if run.link:
            text = f'<a href="{escape(run.link)}">{text}</a>'
        parts.append(text)
    return "".join(parts)


def _render_list_items(items: list[ListItem], ordered: bool) -> str:
    """Render list items recursively."""
    tag = "ol" if ordered else "ul"
    html = f"<{tag}>"
    for item in items:
        html += f"<li>{_render_runs(item.runs)}"
        if item.children:
            html += _render_list_items(item.children, ordered)
        html += "</li>"
    html += f"</{tag}>"
    return html


def render_slide_html(slide: Slide, theme: ThemeConfig) -> str:
    """Render a single slide to HTML."""
    style = ""
    if slide.background:
        style = f' style="background-color: {escape(slide.background)}"'

    parts = [f'<section class="slide" id="{escape(slide.id)}"{style}>']

    for element in slide.elements:
        if isinstance(element, HeadingElement):
            tag = f"h{element.level}"
            parts.append(f"<{tag}>{_render_runs(element.runs)}</{tag}>")

        elif isinstance(element, ParagraphElement):
            parts.append(f"<p>{_render_runs(element.runs)}</p>")

        elif isinstance(element, CodeBlockElement):
            lang_cls = f' class="language-{escape(element.language)}"' if element.language else ""
            parts.append(
                f"<pre><code{lang_cls}>{escape(element.code)}</code></pre>"
            )

        elif isinstance(element, ImageElement):
            alt = escape(element.alt)
            src = escape(element.src)
            size_attrs = ""
            if element.width:
                size_attrs += f' width="{element.width}"'
            if element.height:
                size_attrs += f' height="{element.height}"'
            parts.append(f'<img src="{src}" alt="{alt}"{size_attrs} />')

        elif isinstance(element, TableElement):
            parts.append("<table>")
            for row_idx, row in enumerate(element.rows):
                parts.append("<tr>")
                for cell in row:
                    tag = "th" if cell.is_header else "td"
                    parts.append(f"<{tag}>{_render_runs(cell.runs)}</{tag}>")
                parts.append("</tr>")
            parts.append("</table>")

        elif isinstance(element, ListElement):
            parts.append(_render_list_items(element.items, element.ordered))

    if slide.notes:
        parts.append(f"<!-- notes: {escape(slide.notes)} -->")

    parts.append("</section>")
    return "\n".join(parts)


def render_preview_html(
    presentation: Presentation,
    theme: ThemeConfig,
) -> str:
    """Render a full presentation to an HTML preview page."""
    colors = theme.colors
    fonts = theme.fonts
    sizes = theme.sizes

    slides_html = "\n".join(
        render_slide_html(slide, theme) for slide in presentation.slides
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(presentation.meta.title or 'Slide Preview')}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    font-family: '{fonts.body}', 'Apple SD Gothic Neo', sans-serif;
    background: #E5E7EB;
    padding: 2rem;
}}
.slides-grid {{
    width: 100%;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax({theme.layout.slide_width / theme.layout.slide_height * 540:.0f}px, 1fr));
    gap: 2rem;
    justify-items: center;
    align-items: start;
}}
.slide {{
    width: {theme.layout.slide_width / theme.layout.slide_height * 540:.0f}px;
    height: 540px;
    background: {colors.background};
    color: {colors.text};
    padding: 3rem 4rem;
    border-radius: 4px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    overflow: hidden;
    position: relative;
}}
.slide h1 {{
    font-family: '{fonts.heading}', sans-serif;
    font-size: {sizes.heading1 * 0.75}px;
    color: {colors.heading};
    margin-bottom: 0.8em;
}}
.slide h2 {{
    font-family: '{fonts.heading}', sans-serif;
    font-size: {sizes.heading2 * 0.75}px;
    color: {colors.heading};
    margin-bottom: 0.6em;
}}
.slide h3 {{
    font-family: '{fonts.heading}', sans-serif;
    font-size: {sizes.heading3 * 0.75}px;
    color: {colors.heading};
    margin-bottom: 0.5em;
}}
.slide p {{
    font-size: {sizes.body * 0.75}px;
    line-height: 1.6;
    margin-bottom: 0.5em;
}}
.slide pre {{
    background: {colors.code_bg};
    color: {colors.code_text};
    padding: 1em;
    border-radius: 4px;
    overflow-x: auto;
    margin: 0.5em 0;
}}
.slide code {{
    font-family: '{fonts.code}', 'Courier New', monospace;
    font-size: {sizes.code * 0.75}px;
}}
.slide p > code {{
    background: {colors.code_bg};
    padding: 0.15em 0.3em;
    border-radius: 3px;
}}
.slide img {{
    max-width: 100%;
    max-height: 60%;
    display: block;
    margin: 0.5em auto;
}}
.slide table {{
    border-collapse: collapse;
    width: 100%;
    margin: 0.5em 0;
    font-size: {(sizes.body - 2) * 0.75}px;
}}
.slide th, .slide td {{
    border: 1px solid {colors.table_border};
    padding: 0.4em 0.8em;
    text-align: left;
}}
.slide th {{
    background: {colors.table_header_bg};
    font-weight: bold;
}}
.slide ul, .slide ol {{
    padding-left: 1.5em;
    margin: 0.4em 0;
    font-size: {sizes.body * 0.75}px;
}}
.slide li {{
    margin: 0.2em 0;
    line-height: 1.5;
}}
.slide a {{
    color: {colors.primary};
    text-decoration: underline;
}}
.slide-number {{
    position: absolute;
    bottom: 0.5em;
    right: 1em;
    font-size: 10px;
    color: #999;
}}
</style>
</head>
<body>
<h1 style="font-family: '{fonts.heading}', sans-serif; color: #374151; font-size: 1.5rem;">
{escape(presentation.meta.title or 'Presentation Preview')}
</h1>
<div class="slides-grid">
{slides_html}
</div>
<script>
document.querySelectorAll('.slide').forEach((slide, i) => {{
    const num = document.createElement('span');
    num.className = 'slide-number';
    num.textContent = (i + 1) + ' / ' + document.querySelectorAll('.slide').length;
    slide.appendChild(num);
}});
</script>
</body>
</html>"""
