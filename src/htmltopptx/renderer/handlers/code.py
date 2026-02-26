"""Code block rendering handler."""

from __future__ import annotations

from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.slide import Slide as PptxSlide

from htmltopptx.models.presentation import CodeBlockElement
from htmltopptx.config import ThemeConfig
from htmltopptx.utils.color import parse_color


def render_code_block(
    slide: PptxSlide,
    element: CodeBlockElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a code block with monospace font and background. Returns new top."""
    layout = theme.layout
    code_lines = element.code.split("\n")
    line_height_pt = theme.sizes.code * 1.4
    box_height = max(0.5, (len(code_lines) * line_height_pt) / 72 + 0.3)

    # Limit height to available space
    max_height = layout.slide_height - top - layout.margin_bottom
    box_height = min(box_height, max_height)

    txbox = slide.shapes.add_textbox(
        Inches(layout.margin_left),
        Inches(top),
        Inches(layout.content_width),
        Inches(box_height),
    )

    # Background fill
    fill = txbox.fill
    fill.solid()
    bg_color = parse_color(theme.colors.code_bg)
    if bg_color:
        fill.fore_color.rgb = bg_color

    # Internal margins
    tf = txbox.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.15)
    tf.margin_right = Inches(0.15)
    tf.margin_top = Inches(0.1)
    tf.margin_bottom = Inches(0.1)

    # Render code lines
    for i, line in enumerate(code_lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = Pt(line_height_pt)

        run = p.add_run()
        run.text = line if line else " "  # empty lines need a space
        run.font.name = theme.fonts.code
        run.font.size = Pt(theme.sizes.code)
        code_color = parse_color(theme.colors.code_text)
        if code_color:
            run.font.color.rgb = code_color

    return top + box_height + 0.2
