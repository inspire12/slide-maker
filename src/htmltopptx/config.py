"""Configuration and theme management."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ColorScheme:
    primary: str = "#2563EB"
    secondary: str = "#7C3AED"
    background: str = "#FFFFFF"
    text: str = "#1F2937"
    heading: str = "#111827"
    code_bg: str = "#F3F4F6"
    code_text: str = "#1F2937"
    table_header_bg: str = "#E5E7EB"
    table_border: str = "#D1D5DB"


@dataclass
class FontScheme:
    heading: str = "Pretendard"
    body: str = "Pretendard"
    code: str = "D2Coding"


@dataclass
class SizeScheme:
    heading1: int = 36
    heading2: int = 28
    heading3: int = 24
    heading4: int = 20
    body: int = 18
    code: int = 14
    small: int = 12


@dataclass
class LayoutScheme:
    """Slide layout dimensions and margins in inches."""
    slide_width: float = 13.333
    slide_height: float = 7.5
    margin_left: float = 0.8
    margin_top: float = 1.2
    margin_right: float = 0.8
    margin_bottom: float = 0.5
    title_top: float = 0.4
    title_height: float = 0.8

    @property
    def content_width(self) -> float:
        return self.slide_width - self.margin_left - self.margin_right

    @property
    def content_height(self) -> float:
        return self.slide_height - self.margin_top - self.margin_bottom


@dataclass
class ThemeConfig:
    name: str = "default"
    colors: ColorScheme = field(default_factory=ColorScheme)
    fonts: FontScheme = field(default_factory=FontScheme)
    sizes: SizeScheme = field(default_factory=SizeScheme)
    layout: LayoutScheme = field(default_factory=LayoutScheme)
    template_path: str | None = None  # path to .pptx template


# Built-in themes
BUILTIN_THEMES: dict[str, dict] = {
    "default": {},
    "dark": {
        "colors": {
            "primary": "#60A5FA",
            "secondary": "#A78BFA",
            "background": "#1F2937",
            "text": "#F9FAFB",
            "heading": "#FFFFFF",
            "code_bg": "#374151",
            "code_text": "#E5E7EB",
            "table_header_bg": "#374151",
            "table_border": "#4B5563",
        },
    },
    "corporate": {
        "colors": {
            "primary": "#1E40AF",
            "secondary": "#047857",
            "background": "#FFFFFF",
            "text": "#374151",
            "heading": "#1E3A5F",
            "code_bg": "#F0F4F8",
            "code_text": "#2D3748",
            "table_header_bg": "#E2E8F0",
            "table_border": "#CBD5E0",
        },
        "fonts": {
            "heading": "Arial",
            "body": "Arial",
            "code": "Consolas",
        },
    },
}


def _apply_dict(target, source: dict) -> None:
    """Apply dict values onto a dataclass, ignoring unknown keys."""
    for key, value in source.items():
        if hasattr(target, key):
            setattr(target, key, value)


def load_theme(
    theme_name: str = "default",
    theme_file: Path | None = None,
    template_path: str | None = None,
) -> ThemeConfig:
    """Load theme from built-in name or JSON file.

    Priority: theme_file > theme_name > default.
    template_path overrides any template set in theme.
    """
    config = ThemeConfig()

    # Apply built-in theme
    if theme_name in BUILTIN_THEMES:
        builtin = BUILTIN_THEMES[theme_name]
        config.name = theme_name
        if "colors" in builtin:
            _apply_dict(config.colors, builtin["colors"])
        if "fonts" in builtin:
            _apply_dict(config.fonts, builtin["fonts"])
        if "sizes" in builtin:
            _apply_dict(config.sizes, builtin["sizes"])
        if "layout" in builtin:
            _apply_dict(config.layout, builtin["layout"])

    # Override with theme file
    if theme_file and theme_file.exists():
        data = json.loads(theme_file.read_text(encoding="utf-8"))
        config.name = data.get("name", config.name)
        if "colors" in data:
            _apply_dict(config.colors, data["colors"])
        if "fonts" in data:
            _apply_dict(config.fonts, data["fonts"])
        if "sizes" in data:
            _apply_dict(config.sizes, data["sizes"])
        if "layout" in data:
            _apply_dict(config.layout, data["layout"])
        if "template" in data:
            config.template_path = data["template"]

    # CLI template override
    if template_path:
        config.template_path = template_path

    return config
