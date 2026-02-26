"""Text rendering handlers: headings and paragraphs."""

from __future__ import annotations

from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.slide import Slide as PptxSlide

from htmltopptx.models.presentation import (
    HeadingElement,
    ParagraphElement,
    TextRun,
)
from htmltopptx.config import ThemeConfig
from htmltopptx.utils.color import parse_color


def _apply_run_format(pptx_run, run: TextRun, theme: ThemeConfig) -> None:
    """Apply formatting from a TextRun to a pptx Run."""
    pptx_run.text = run.text
    font = pptx_run.font

    if run.bold:
        font.bold = True
    if run.italic:
        font.italic = True
    if run.code:
        font.name = theme.fonts.code
        font.size = Pt(theme.sizes.code)
    if run.color:
        color = parse_color(run.color)
        if color:
            font.color.rgb = color
    if run.font_size:
        font.size = Pt(run.font_size)
    if run.font_name:
        font.name = run.font_name
    if run.link:
        pptx_run.hyperlink.address = run.link


def render_heading(
    slide: PptxSlide,
    element: HeadingElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a heading element onto the slide. Returns new top position."""
    layout = theme.layout
    size_map = {
        1: theme.sizes.heading1,
        2: theme.sizes.heading2,
        3: theme.sizes.heading3,
        4: theme.sizes.heading4,
        5: theme.sizes.heading4,
        6: theme.sizes.heading4,
    }
    font_size = size_map.get(element.level, theme.sizes.heading3)

    # H1 uses title position, others use content area
    if element.level == 1:
        box_top = layout.title_top
        box_height = layout.title_height
    else:
        box_top = top
        box_height = font_size * 2.0 / 72  # rough height in inches

    txbox = slide.shapes.add_textbox(
        Inches(layout.margin_left),
        Inches(box_top),
        Inches(layout.content_width),
        Inches(box_height),
    )
    tf = txbox.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    for i, run in enumerate(element.runs):
        if i == 0:
            r = p.runs[0] if p.runs else p.add_run()
        else:
            r = p.add_run()
        _apply_run_format(r, run, theme)
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.name = theme.fonts.heading
        heading_color = parse_color(theme.colors.heading)
        if heading_color:
            r.font.color.rgb = heading_color

    if element.level == 1:
        return layout.margin_top
    return box_top + box_height + 0.1


def render_paragraph(
    slide: PptxSlide,
    element: ParagraphElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a paragraph element. Returns new top position."""
    layout = theme.layout
    font_size = theme.sizes.body

    # Estimate height
    text_len = len(element.text)
    chars_per_line = int(layout.content_width * 72 / (font_size * 0.6))
    num_lines = max(1, (text_len // chars_per_line) + 1)
    box_height = num_lines * font_size * 1.5 / 72

    txbox = slide.shapes.add_textbox(
        Inches(layout.margin_left),
        Inches(top),
        Inches(layout.content_width),
        Inches(box_height),
    )
    tf = txbox.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    for i, run in enumerate(element.runs):
        if i == 0:
            r = p.runs[0] if p.runs else p.add_run()
        else:
            r = p.add_run()
        _apply_run_format(r, run, theme)
        if not run.font_size:
            r.font.size = Pt(font_size)
        if not run.font_name and not run.code:
            r.font.name = theme.fonts.body
        text_color = parse_color(theme.colors.text)
        if text_color and not run.color:
            r.font.color.rgb = text_color

    return top + box_height + 0.15
