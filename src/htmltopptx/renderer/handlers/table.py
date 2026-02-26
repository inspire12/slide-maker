"""Table rendering handler."""

from __future__ import annotations

from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.slide import Slide as PptxSlide

from htmltopptx.models.presentation import TableElement
from htmltopptx.config import ThemeConfig
from htmltopptx.utils.color import parse_color


def render_table(
    slide: PptxSlide,
    element: TableElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a table element. Returns new top position."""
    layout = theme.layout

    if not element.rows:
        return top

    num_rows = element.num_rows
    num_cols = element.num_cols
    row_height = 0.4  # inches per row
    table_height = num_rows * row_height
    max_height = layout.slide_height - top - layout.margin_bottom
    table_height = min(table_height, max_height)

    col_width = layout.content_width / num_cols

    table_shape = slide.shapes.add_table(
        num_rows,
        num_cols,
        Inches(layout.margin_left),
        Inches(top),
        Inches(layout.content_width),
        Inches(table_height),
    )
    table = table_shape.table

    # Style the table
    for row_idx, row_data in enumerate(element.rows):
        for col_idx, cell_data in enumerate(row_data):
            if col_idx >= num_cols or row_idx >= num_rows:
                continue
            cell = table.cell(row_idx, col_idx)

            # Set text
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]

            for i, run in enumerate(cell_data.runs):
                if i == 0:
                    r = p.runs[0] if p.runs else p.add_run()
                else:
                    r = p.add_run()
                r.text = run.text
                r.font.size = Pt(theme.sizes.body - 2)
                r.font.name = theme.fonts.body
                if run.bold or cell_data.is_header:
                    r.font.bold = True

            # Header row styling
            if cell_data.is_header:
                fill = cell.fill
                fill.solid()
                header_bg = parse_color(theme.colors.table_header_bg)
                if header_bg:
                    fill.fore_color.rgb = header_bg

    return top + table_height + 0.2
