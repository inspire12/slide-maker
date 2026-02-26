"""Unit conversion utilities for PPTX."""

from __future__ import annotations

from pptx.util import Inches, Pt, Emu


def inches(value: float) -> int:
    """Convert inches to EMU."""
    return Inches(value)


def pt(value: float) -> int:
    """Convert points to EMU."""
    return Pt(value)


def px_to_emu(px: int) -> int:
    """Convert pixels to EMU (assuming 96 DPI)."""
    return int(px * 914400 / 96)


def px_to_inches(px: int) -> float:
    """Convert pixels to inches (assuming 96 DPI)."""
    return px / 96.0


def parse_css_size(value: str) -> int | None:
    """Parse a CSS size value to points.

    Supports: px, pt, em, rem.
    Returns None for unsupported units.
    """
    value = value.strip().lower()

    if value.endswith("px"):
        try:
            return int(float(value[:-2]) * 0.75)  # px to pt
        except ValueError:
            return None

    if value.endswith("pt"):
        try:
            return int(float(value[:-2]))
        except ValueError:
            return None

    if value.endswith("em") or value.endswith("rem"):
        suffix_len = 3 if value.endswith("rem") else 2
        try:
            return int(float(value[:-suffix_len]) * 16 * 0.75)  # em → px → pt
        except ValueError:
            return None

    # Plain number → treat as pt
    try:
        return int(float(value))
    except ValueError:
        return None
