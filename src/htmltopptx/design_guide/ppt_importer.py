"""Import PPT template into JSON presets and local assets."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from pptx import Presentation as PptxPresentation

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def _normalize_name(name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip())
    normalized = normalized.strip("-")
    return normalized or "preset"


def _round(v: float) -> float:
    return round(v, 4)


def _inches(length: Any) -> float:
    if length is None:
        return 0.0
    return float(length.inches)


def _extract_layouts(pptx: Any) -> list[dict[str, Any]]:
    layouts: list[dict[str, Any]] = []
    for idx, layout in enumerate(pptx.slide_layouts):
        placeholders = []
        for ph in layout.placeholders:
            ph_type = str(ph.placeholder_format.type).split(" ", 1)[0].lower()
            placeholders.append(
                {
                    "idx": ph.placeholder_format.idx,
                    "name": ph.name,
                    "type": ph_type,
                    "left": _round(ph.left.inches),
                    "top": _round(ph.top.inches),
                    "width": _round(ph.width.inches),
                    "height": _round(ph.height.inches),
                }
            )

        layouts.append(
            {
                "index": idx,
                "name": layout.name,
                "placeholders": placeholders,
            }
        )
    return layouts


def _extract_font_names(pptx: Any) -> set[str]:
    names: set[str] = set()
    for slide in pptx.slides:
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.font and run.font.name:
                        names.add(run.font.name)
    return names


def _extract_theme_tokens(template_path: Path, font_names: set[str]) -> dict[str, Any]:
    tokens: dict[str, Any] = {
        "colors": {},
        "fonts": {
            "heading": None,
            "body": None,
            "code": None,
            "all": sorted(font_names),
        },
    }

    with zipfile.ZipFile(template_path) as zf:
        theme_name = "ppt/theme/theme1.xml"
        if theme_name not in zf.namelist():
            return tokens

        root = ElementTree.fromstring(zf.read(theme_name))

        major_latin = root.find(".//a:majorFont/a:latin", NS)
        minor_latin = root.find(".//a:minorFont/a:latin", NS)
        if major_latin is not None:
            tokens["fonts"]["heading"] = major_latin.get("typeface")
        if minor_latin is not None:
            tokens["fonts"]["body"] = minor_latin.get("typeface")

        clr_scheme = root.find(".//a:clrScheme", NS)
        if clr_scheme is not None:
            for child in clr_scheme:
                color_name = child.tag.rsplit("}", 1)[-1]
                srgb = child.find("a:srgbClr", NS)
                sys = child.find("a:sysClr", NS)
                if srgb is not None and srgb.get("val"):
                    tokens["colors"][color_name] = f"#{srgb.get('val')}"
                elif sys is not None and sys.get("lastClr"):
                    tokens["colors"][color_name] = f"#{sys.get('lastClr')}"

    return tokens


def _extract_backgrounds(pptx: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, slide in enumerate(pptx.slides, start=1):
        color = None
        try:
            rgb = slide.background.fill.fore_color.rgb
            if rgb is not None:
                color = f"#{rgb}"
        except Exception:
            color = None

        out.append(
            {
                "slide": idx,
                "color": color,
                "image": None,
            }
        )
    return out


def _extract_assets(template_path: Path, preset_dir: Path) -> dict[str, list[str]]:
    images_dir = preset_dir / "images"
    fonts_dir = preset_dir / "fonts"
    images_dir.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)

    image_paths: list[str] = []
    font_paths: list[str] = []

    with zipfile.ZipFile(template_path) as zf:
        for name in zf.namelist():
            if name.startswith("ppt/media/") and not name.endswith("/"):
                filename = Path(name).name
                out_path = images_dir / filename
                out_path.write_bytes(zf.read(name))
                image_paths.append(str(out_path.relative_to(preset_dir)))
            elif name.startswith("ppt/fonts/") and not name.endswith("/"):
                filename = Path(name).name
                out_path = fonts_dir / filename
                out_path.write_bytes(zf.read(name))
                font_paths.append(str(out_path.relative_to(preset_dir)))

    return {
        "images": sorted(image_paths),
        "font_files": sorted(font_paths),
    }


def import_template_to_preset(template_path: Path, presets_root: Path, name: str) -> Path:
    """Import PPTX template as a preset JSON with extracted assets."""
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    preset_name = _normalize_name(name)
    preset_dir = presets_root / preset_name
    preset_dir.mkdir(parents=True, exist_ok=True)

    pptx = PptxPresentation(str(template_path))
    font_names = _extract_font_names(pptx)
    theme_tokens = _extract_theme_tokens(template_path, font_names)
    assets = _extract_assets(template_path, preset_dir)

    preset = {
        "meta": {
            "name": preset_name,
            "source_template": str(template_path),
            "slide_width_in": _round(_inches(pptx.slide_width)),
            "slide_height_in": _round(_inches(pptx.slide_height)),
        },
        "theme": theme_tokens,
        "layouts": _extract_layouts(pptx),
        "backgrounds": _extract_backgrounds(pptx),
        "assets": assets,
    }

    output_path = preset_dir / f"{preset_name}.json"
    output_path.write_text(json.dumps(preset, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
