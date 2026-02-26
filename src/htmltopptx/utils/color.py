"""CSS color to PPTX RGBColor conversion."""

from __future__ import annotations

from pptx.dml.color import RGBColor

# Named CSS colors (subset commonly used)
_CSS_COLORS: dict[str, str | None] = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#FF0000",
    "green": "#008000",
    "blue": "#0000FF",
    "yellow": "#FFFF00",
    "gray": "#808080",
    "grey": "#808080",
    "orange": "#FFA500",
    "purple": "#800080",
    "navy": "#000080",
    "teal": "#008080",
    "silver": "#C0C0C0",
    "maroon": "#800000",
    "lime": "#00FF00",
    "aqua": "#00FFFF",
    "fuchsia": "#FF00FF",
    "olive": "#808000",
    "transparent": None,
}


def parse_color(color_str: str | None) -> RGBColor | None:
    """Parse a CSS color string to pptx RGBColor.

    Supports: #RGB, #RRGGBB, rgb(r,g,b), named colors.
    Returns None for invalid or transparent colors.
    """
    if not color_str:
        return None

    color_str = color_str.strip().lower()

    # Named color
    if color_str in _CSS_COLORS:
        hex_val = _CSS_COLORS[color_str]
        if hex_val is None:
            return None
        color_str = hex_val

    # #RGB shorthand
    if len(color_str) == 4 and color_str.startswith("#"):
        r, g, b = color_str[1], color_str[2], color_str[3]
        color_str = f"#{r}{r}{g}{g}{b}{b}"

    # #RRGGBB
    if len(color_str) == 7 and color_str.startswith("#"):
        try:
            r_val = int(color_str[1:3], 16)
            g_val = int(color_str[3:5], 16)
            b_val = int(color_str[5:7], 16)
            return RGBColor(r_val, g_val, b_val)
        except ValueError:
            return None

    # rgb(r, g, b)
    if color_str.startswith("rgb(") and color_str.endswith(")"):
        try:
            parts = color_str[4:-1].split(",")
            r_val = int(parts[0].strip())
            g_val = int(parts[1].strip())
            b_val = int(parts[2].strip())
            return RGBColor(r_val, g_val, b_val)
        except (ValueError, IndexError):
            return None

    return None
