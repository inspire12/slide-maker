"""Image rendering handler."""

from __future__ import annotations

import logging
from pathlib import Path

from pptx.util import Inches, Emu
from pptx.slide import Slide as PptxSlide

from htmltopptx.models.presentation import ImageElement
from htmltopptx.config import ThemeConfig

logger = logging.getLogger(__name__)


def render_image(
    slide: PptxSlide,
    element: ImageElement,
    theme: ThemeConfig,
    top: float,
    base_dir: Path | None = None,
) -> float:
    """Render an image element. Returns new top position."""
    layout = theme.layout

    # Resolve image path
    img_path = Path(element.src)
    if not img_path.is_absolute() and base_dir:
        img_path = base_dir / element.src

    if not img_path.exists():
        logger.warning(f"Image not found: {img_path}, adding placeholder")
        return _render_placeholder(slide, element, theme, top)

    # Get image dimensions
    try:
        from PIL import Image
        with Image.open(img_path) as img:
            img_w, img_h = img.size
    except Exception:
        img_w, img_h = 800, 600

    # Calculate dimensions to fit in content area
    max_width = layout.content_width
    max_height = layout.slide_height - top - layout.margin_bottom

    # Use explicit dimensions if provided
    if element.width and element.height:
        display_w = element.width / 96  # px to inches
        display_h = element.height / 96
    else:
        aspect = img_w / img_h if img_h else 1
        display_w = min(max_width, img_w / 96)
        display_h = display_w / aspect

        if display_h > max_height:
            display_h = max_height
            display_w = display_h * aspect

    # Center horizontally
    left = layout.margin_left + (max_width - display_w) / 2

    slide.shapes.add_picture(
        str(img_path),
        Inches(left),
        Inches(top),
        Inches(display_w),
        Inches(display_h),
    )

    return top + display_h + 0.2


def _render_placeholder(
    slide: PptxSlide,
    element: ImageElement,
    theme: ThemeConfig,
    top: float,
) -> float:
    """Render a placeholder box for missing images."""
    from pptx.util import Pt
    from htmltopptx.utils.color import parse_color

    layout = theme.layout
    box_h = 2.0

    txbox = slide.shapes.add_textbox(
        Inches(layout.margin_left + 1),
        Inches(top),
        Inches(layout.content_width - 2),
        Inches(box_h),
    )
    fill = txbox.fill
    fill.solid()
    fill.fore_color.rgb = parse_color("#F3F4F6") or parse_color("#CCCCCC")

    tf = txbox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = 1  # center
    run = p.add_run()
    run.text = f"[Image: {element.alt or element.src}]"
    run.font.size = Pt(14)
    run.font.color.rgb = parse_color("#9CA3AF")

    return top + box_h + 0.2
