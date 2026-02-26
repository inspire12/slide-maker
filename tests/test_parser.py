"""Tests for markdown and HTML parsers."""

import pytest

from htmltopptx.parser.markdown_parser import parse_markdown
from htmltopptx.parser.html_parser import parse_html_slide, apply_overrides
from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ImageElement,
    ListElement,
    ParagraphElement,
    TableElement,
)


class TestMarkdownParser:
    def test_basic_slide_split(self):
        md = "# Slide 1\n\nContent\n\n---\n\n# Slide 2\n\nMore content"
        pres = parse_markdown(md)
        assert len(pres.slides) == 2

    def test_frontmatter(self):
        md = '---\ntitle: "Test"\ntheme: "dark"\n---\n\n# Hello'
        pres = parse_markdown(md)
        assert pres.meta.title == "Test"
        assert pres.meta.theme == "dark"
        assert len(pres.slides) == 1

    def test_heading_levels(self):
        md = "# H1\n\n## H2\n\n### H3"
        pres = parse_markdown(md)
        slide = pres.slides[0]
        headings = [e for e in slide.elements if isinstance(e, HeadingElement)]
        assert len(headings) == 3
        assert headings[0].level == 1
        assert headings[1].level == 2
        assert headings[2].level == 3

    def test_paragraph(self):
        md = "# Title\n\nThis is a paragraph."
        pres = parse_markdown(md)
        paragraphs = [e for e in pres.slides[0].elements if isinstance(e, ParagraphElement)]
        assert len(paragraphs) == 1
        assert paragraphs[0].text == "This is a paragraph."

    def test_inline_formatting(self):
        md = "# T\n\nThis is **bold** and *italic* and `code`."
        pres = parse_markdown(md)
        p = [e for e in pres.slides[0].elements if isinstance(e, ParagraphElement)][0]
        runs = p.runs
        bold_runs = [r for r in runs if r.bold]
        italic_runs = [r for r in runs if r.italic]
        code_runs = [r for r in runs if r.code]
        assert len(bold_runs) == 1
        assert bold_runs[0].text == "bold"
        assert len(italic_runs) == 1
        assert len(code_runs) == 1

    def test_code_block(self):
        md = "# Code\n\n```python\ndef hello():\n    print('hi')\n```"
        pres = parse_markdown(md)
        code_blocks = [e for e in pres.slides[0].elements if isinstance(e, CodeBlockElement)]
        assert len(code_blocks) == 1
        assert code_blocks[0].language == "python"
        assert "def hello():" in code_blocks[0].code

    def test_unordered_list(self):
        md = "# List\n\n- item 1\n- item 2\n  - sub item"
        pres = parse_markdown(md)
        lists = [e for e in pres.slides[0].elements if isinstance(e, ListElement)]
        assert len(lists) == 1
        assert not lists[0].ordered
        assert len(lists[0].items) >= 2

    def test_ordered_list(self):
        md = "# List\n\n1. first\n2. second\n3. third"
        pres = parse_markdown(md)
        lists = [e for e in pres.slides[0].elements if isinstance(e, ListElement)]
        assert len(lists) == 1
        assert lists[0].ordered

    def test_image(self):
        md = "# Img\n\n![alt text](./image.png)"
        pres = parse_markdown(md)
        images = [e for e in pres.slides[0].elements if isinstance(e, ImageElement)]
        assert len(images) == 1
        assert images[0].alt == "alt text"
        assert images[0].src == "./image.png"

    def test_table(self):
        md = "# Table\n\n| A | B |\n|---|---|\n| 1 | 2 |"
        pres = parse_markdown(md)
        tables = [e for e in pres.slides[0].elements if isinstance(e, TableElement)]
        assert len(tables) == 1
        assert tables[0].num_rows == 2  # header + 1 data row (separator skipped)
        assert tables[0].num_cols == 2

    def test_speaker_notes(self):
        md = "<!-- notes: This is a note -->\n# Slide\n\nContent"
        pres = parse_markdown(md)
        assert pres.slides[0].notes == "This is a note"

    def test_slide_ids(self):
        md = "# S1\n\n---\n\n# S2\n\n---\n\n# S3"
        pres = parse_markdown(md)
        assert pres.slides[0].id == "slide-01"
        assert pres.slides[1].id == "slide-02"
        assert pres.slides[2].id == "slide-03"

    def test_link_inline(self):
        md = "# T\n\nVisit [Google](https://google.com) for more."
        pres = parse_markdown(md)
        p = [e for e in pres.slides[0].elements if isinstance(e, ParagraphElement)][0]
        link_runs = [r for r in p.runs if r.link]
        assert len(link_runs) == 1
        assert link_runs[0].link == "https://google.com"
        assert link_runs[0].text == "Google"

    def test_template_in_frontmatter(self):
        md = '---\ntitle: "Test"\ntemplate: "base.pptx"\n---\n\n# Hello'
        pres = parse_markdown(md)
        assert pres.meta.template == "base.pptx"


class TestHTMLParser:
    def test_basic_heading(self):
        html = "<h1>Title</h1><p>Body text</p>"
        slide = parse_html_slide(html)
        assert slide.source == "html_override"
        headings = [e for e in slide.elements if isinstance(e, HeadingElement)]
        assert len(headings) == 1
        assert headings[0].text == "Title"

    def test_code_block(self):
        html = '<pre><code class="language-python">print("hello")</code></pre>'
        slide = parse_html_slide(html)
        codes = [e for e in slide.elements if isinstance(e, CodeBlockElement)]
        assert len(codes) == 1
        assert codes[0].language == "python"
        assert 'print("hello")' in codes[0].code

    def test_list(self):
        html = "<ul><li>A</li><li>B</li></ul>"
        slide = parse_html_slide(html)
        lists = [e for e in slide.elements if isinstance(e, ListElement)]
        assert len(lists) == 1
        assert len(lists[0].items) == 2

    def test_table(self):
        html = "<table><tr><th>H1</th><th>H2</th></tr><tr><td>A</td><td>B</td></tr></table>"
        slide = parse_html_slide(html)
        tables = [e for e in slide.elements if isinstance(e, TableElement)]
        assert len(tables) == 1
        assert tables[0].num_rows == 2

    def test_html_notes(self):
        html = "<!-- notes: Speaker note here --><h1>Title</h1>"
        slide = parse_html_slide(html)
        assert slide.notes == "Speaker note here"

    def test_inline_formatting(self):
        html = "<p>This is <strong>bold</strong> and <em>italic</em></p>"
        slide = parse_html_slide(html)
        p = [e for e in slide.elements if isinstance(e, ParagraphElement)][0]
        bold_runs = [r for r in p.runs if r.bold]
        italic_runs = [r for r in p.runs if r.italic]
        assert len(bold_runs) >= 1
        assert len(italic_runs) >= 1


class TestOverrides:
    def test_apply_overrides(self):
        from htmltopptx.models.presentation import Slide
        slides = [
            Slide(id="slide-01", source="markdown"),
            Slide(id="slide-02", source="markdown"),
            Slide(id="slide-03", source="markdown"),
        ]
        override = Slide(id="slide-02", source="html_override")
        result = apply_overrides(slides, {"slide-02": override})
        assert result[0].source == "markdown"
        assert result[1].source == "html_override"
        assert result[2].source == "markdown"
