"""List rendering handler."""

from __future__ import annotations

from pptx.util import Inches, Pt
from pptx.slide import Slide as PptxSlide

from htmltopptx.models.presentation import ListElement, ListItem
from htmltopptx.config import ThemeConfig
from htmltopptx.utils.color import parse_color


def _flatten_items(items: list[ListItem]) -> list[ListItem]:
    """Flatten nested items into a flat list preserving levels."""
    result = []
    for item in items:
        result.append(item)
        if item.children:
            result.extend(_flatten_items(item.children))
    return result


def render_list(
    slide: PptxSlide,
    element: ListElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a list element with bullets/numbers. Returns new top position."""
    layout = theme.layout
    flat_items = _flatten_items(element.items)

    if not flat_items:
        return top

    line_height_pt = theme.sizes.body * 1.6
    box_height = len(flat_items) * line_height_pt / 72 + 0.2
    max_height = layout.slide_height - top - layout.margin_bottom
    box_height = min(box_height, max_height)

    txbox = slide.shapes.add_textbox(
        Inches(layout.margin_left),
        Inches(top),
        Inches(layout.content_width),
        Inches(box_height),
    )
    tf = txbox.text_frame
    tf.word_wrap = True

    text_color = parse_color(theme.colors.text)

    for i, item in enumerate(flat_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        # Indent based on level
        indent = item.level * 0.4
        p.level = min(item.level, 8)
        p.space_before = Pt(2)
        p.space_after = Pt(2)

        # Bullet/number prefix
        if element.ordered:
            prefix = f"{i + 1}. "
        else:
            bullets = ["•", "◦", "▪"]
            prefix = bullets[min(item.level, len(bullets) - 1)] + " "

        # Add prefix run
        prefix_run = p.add_run()
        prefix_run.text = prefix
        prefix_run.font.size = Pt(theme.sizes.body)
        prefix_run.font.name = theme.fonts.body
        if text_color:
            prefix_run.font.color.rgb = text_color

        # Add content runs
        for run in item.runs:
            r = p.add_run()
            r.text = run.text
            r.font.size = Pt(theme.sizes.body)
            r.font.name = theme.fonts.body
            if run.bold:
                r.font.bold = True
            if run.italic:
                r.font.italic = True
            if run.code:
                r.font.name = theme.fonts.code
                r.font.size = Pt(theme.sizes.code)
            if text_color and not run.color:
                r.font.color.rgb = text_color

    return top + box_height + 0.15
