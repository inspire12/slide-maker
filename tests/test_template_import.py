"""Tests for PPT template import to preset JSON."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
from PIL import Image
from pptx import Presentation

from htmltopptx.cli import main
from htmltopptx.design_guide.ppt_importer import import_template_to_preset


def _create_sample_template(path: Path) -> None:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    if slide.shapes.title:
        slide.shapes.title.text = "Template Title"

    # Add one image asset so importer can extract related images.
    img_path = path.parent / "sample.png"
    Image.new("RGB", (32, 32), color=(200, 30, 30)).save(img_path)
    slide.shapes.add_picture(str(img_path), left=0, top=0)

    prs.save(path)


def test_import_template_to_preset_creates_json_and_assets(tmp_path: Path):
    template_path = tmp_path / "template.pptx"
    _create_sample_template(template_path)

    preset_json = import_template_to_preset(
        template_path=template_path,
        presets_root=tmp_path / "presets",
        name="lecture-template",
    )

    assert preset_json.exists()

    data = json.loads(preset_json.read_text(encoding="utf-8"))
    assert data["meta"]["name"] == "lecture-template"
    assert data["layouts"]
    assert "fonts" in data["theme"]
    assert "images" in data["assets"]
    assert len(data["assets"]["images"]) >= 1

    image_path = preset_json.parent / data["assets"]["images"][0]
    assert image_path.exists()


def test_template_import_cli_creates_preset(tmp_path: Path):
    template_path = tmp_path / "template.pptx"
    _create_sample_template(template_path)

    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "template-import",
            str(template_path),
            "--name",
            "cli-template",
            "--output-dir",
            str(tmp_path / "presets"),
        ],
    )

    assert result.exit_code == 0
    assert (tmp_path / "presets" / "cli-template" / "cli-template.json").exists()
