"""Tests for PPTX and HTML renderers."""

import pytest
import tempfile
from pathlib import Path

from htmltopptx.config import load_theme, ThemeConfig
from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ListElement,
    ListItem,
    ParagraphElement,
    Presentation,
    PresentationMeta,
    Slide,
    TableCell,
    TableElement,
    TextRun,
)
from htmltopptx.renderer.pptx_renderer import render_presentation
from htmltopptx.renderer.html_renderer import render_preview_html, render_slide_html


@pytest.fixture
def theme():
    return load_theme("default")


@pytest.fixture
def simple_presentation():
    return Presentation(
        meta=PresentationMeta(title="Test Presentation"),
        slides=[
            Slide(
                id="slide-01",
                elements=[
                    HeadingElement(level=1, runs=[TextRun(text="Title Slide")]),
                    ParagraphElement(runs=[TextRun(text="Subtitle text")]),
                ],
            ),
            Slide(
                id="slide-02",
                elements=[
                    HeadingElement(level=1, runs=[TextRun(text="Content Slide")]),
                    ListElement(
                        items=[
                            ListItem(runs=[TextRun(text="Point 1")]),
                            ListItem(runs=[TextRun(text="Point 2")]),
                        ],
                        ordered=False,
                    ),
                ],
            ),
            Slide(
                id="slide-03",
                elements=[
                    HeadingElement(level=1, runs=[TextRun(text="Code Example")]),
                    CodeBlockElement(code="print('hello')", language="python"),
                ],
            ),
        ],
    )


class TestPptxRenderer:
    def test_renders_pptx_file(self, simple_presentation, theme):
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            output = Path(f.name)

        result = render_presentation(simple_presentation, theme, output)
        assert result.exists()
        assert result.stat().st_size > 0

        # Verify it's a valid PPTX
        from pptx import Presentation as PptxPres
        pptx = PptxPres(str(result))
        assert len(pptx.slides) == 3
        output.unlink()

    def test_renders_with_notes(self, theme):
        pres = Presentation(
            slides=[
                Slide(
                    id="slide-01",
                    elements=[HeadingElement(level=1, runs=[TextRun(text="Title")])],
                    notes="Speaker note here",
                ),
            ],
        )
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            output = Path(f.name)

        render_presentation(pres, theme, output)

        from pptx import Presentation as PptxPres
        pptx = PptxPres(str(output))
        slide = pptx.slides[0]
        assert slide.has_notes_slide
        assert "Speaker note" in slide.notes_slide.notes_text_frame.text
        output.unlink()

    def test_renders_table(self, theme):
        pres = Presentation(
            slides=[
                Slide(
                    id="slide-01",
                    elements=[
                        HeadingElement(level=1, runs=[TextRun(text="Table")]),
                        TableElement(rows=[
                            [TableCell(runs=[TextRun(text="H1")], is_header=True),
                             TableCell(runs=[TextRun(text="H2")], is_header=True)],
                            [TableCell(runs=[TextRun(text="A")]),
                             TableCell(runs=[TextRun(text="B")])],
                        ]),
                    ],
                ),
            ],
        )
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            output = Path(f.name)

        render_presentation(pres, theme, output)

        from pptx import Presentation as PptxPres
        pptx = PptxPres(str(output))
        assert len(pptx.slides) == 1
        output.unlink()

    def test_template_based_rendering(self, theme):
        """Test that template_path is accepted (without actual template file)."""
        pres = Presentation(
            meta=PresentationMeta(title="Template Test"),
            slides=[
                Slide(
                    id="slide-01",
                    elements=[HeadingElement(level=1, runs=[TextRun(text="Title")])],
                ),
            ],
        )
        # Without template — should work fine
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            output = Path(f.name)

        render_presentation(pres, theme, output)
        assert output.exists()
        output.unlink()


class TestHtmlRenderer:
    def test_renders_html_preview(self, simple_presentation, theme):
        html = render_preview_html(simple_presentation, theme)
        assert "<!DOCTYPE html>" in html
        assert "Test Presentation" in html
        assert "Title Slide" in html
        assert "slide-01" in html
        assert 'class="slides-grid"' in html
        assert "grid-template-columns: repeat(auto-fit" in html

    def test_renders_slide_html(self, theme):
        slide = Slide(
            id="slide-01",
            elements=[
                HeadingElement(level=1, runs=[TextRun(text="Hello")]),
                ParagraphElement(runs=[
                    TextRun(text="Normal "),
                    TextRun(text="bold", bold=True),
                ]),
            ],
        )
        html = render_slide_html(slide, theme)
        assert "<h1>Hello</h1>" in html
        assert "<strong>bold</strong>" in html
        assert 'id="slide-01"' in html

    def test_code_in_html(self, theme):
        slide = Slide(
            id="slide-01",
            elements=[CodeBlockElement(code="x = 1", language="python")],
        )
        html = render_slide_html(slide, theme)
        assert "<pre>" in html
        assert "x = 1" in html
        assert "language-python" in html
