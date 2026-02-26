"""HTML override to IR parser using stdlib html.parser."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ImageElement,
    ListElement,
    ListItem,
    ParagraphElement,
    Slide,
    TableCell,
    TableElement,
    TextRun,
)


class _SlideHTMLParser(HTMLParser):
    """Parse HTML into IR slide elements."""

    def __init__(self) -> None:
        super().__init__()
        self.elements: list = []
        self._stack: list[str] = []  # tag stack
        self._current_runs: list[TextRun] = []
        self._text_buf: str = ""
        self._attrs_stack: list[dict[str, str | None]] = []

        # Code block state
        self._in_code = False
        self._code_lang: str | None = None
        self._code_buf: str = ""

        # List state
        self._in_list = False
        self._list_ordered = False
        self._list_items: list[ListItem] = []
        self._list_level = 0

        # Table state
        self._in_table = False
        self._table_rows: list[list[TableCell]] = []
        self._current_row: list[TableCell] = []
        self._in_header = False

        # Notes
        self.notes: str | None = None
        self.background: str | None = None
        self._inline_tags = {"strong", "b", "em", "i", "a", "code"}

    def _flush_text(self) -> None:
        """Flush accumulated text into a TextRun."""
        if self._text_buf:
            bold = "strong" in self._stack or "b" in self._stack
            italic = "em" in self._stack or "i" in self._stack
            code = "code" in self._stack and "pre" not in self._stack
            link = None
            for tag, attrs in zip(
                reversed(self._stack),
                reversed(self._attrs_stack),
                strict=False,
            ):
                if tag == "a":
                    link = attrs.get("href")
                    break

            self._current_runs.append(TextRun(
                text=self._text_buf,
                bold=bold,
                italic=italic,
                code=code,
                link=link,
            ))
            self._text_buf = ""

    def _get_attr(self, attrs: list[tuple[str, str | None]], key: str) -> str | None:
        for k, v in attrs:
            if k == key:
                return v
        return None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Flush before inline-tag transitions so style boundaries become separate runs.
        if tag in self._inline_tags and not self._in_code:
            self._flush_text()

        attr_dict = dict(attrs)
        self._stack.append(tag)
        self._attrs_stack.append(attr_dict)

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_text()
            self._current_runs = []

        elif tag == "pre":
            self._in_code = True
            self._code_buf = ""

        elif tag == "code" and self._in_code:
            cls = attr_dict.get("class") or ""
            self._code_lang = cls.replace("language-", "") or None

        elif tag == "img":
            self._flush_text()
            src = attr_dict.get("src") or ""
            alt = attr_dict.get("alt") or ""
            width = None
            height = None
            width_attr = attr_dict.get("width")
            if width_attr is not None:
                try:
                    width = int(width_attr)
                except (ValueError, TypeError):
                    pass
            height_attr = attr_dict.get("height")
            if height_attr is not None:
                try:
                    height = int(height_attr)
                except (ValueError, TypeError):
                    pass
            self.elements.append(ImageElement(src=src, alt=alt, width=width, height=height))

        elif tag in ("ul", "ol"):
            if not self._in_list:
                self._in_list = True
                self._list_ordered = (tag == "ol")
                self._list_items = []
                self._list_level = 0
            else:
                self._list_level += 1

        elif tag == "li":
            self._current_runs = []

        elif tag == "table":
            self._in_table = True
            self._table_rows = []

        elif tag == "thead":
            self._in_header = True

        elif tag == "tbody":
            self._in_header = False

        elif tag == "tr":
            self._current_row = []

        elif tag in ("td", "th"):
            self._current_runs = []
            if tag == "th":
                self._in_header = True

        elif tag == "section" or tag == "div":
            bg = attr_dict.get("data-background") or attr_dict.get("style") or ""
            if "background" in bg:
                # Extract color from style
                import re
                m = re.search(r"background(?:-color)?:\s*([^;]+)", bg)
                if m:
                    self.background = m.group(1).strip()
                else:
                    self.background = bg

        elif tag == "p":
            self._flush_text()
            self._current_runs = []

    def handle_endtag(self, tag: str) -> None:
        # Flush while current inline style is still active.
        if tag in self._inline_tags and not self._in_code:
            self._flush_text()

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_text()
            level = int(tag[1])
            self.elements.append(HeadingElement(level=level, runs=list(self._current_runs)))
            self._current_runs = []

        elif tag == "pre":
            self._in_code = False
            self.elements.append(CodeBlockElement(
                code=self._code_buf.strip(),
                language=self._code_lang,
            ))
            self._code_buf = ""
            self._code_lang = None

        elif tag == "p" and not self._in_code:
            self._flush_text()
            if self._current_runs:
                self.elements.append(ParagraphElement(runs=list(self._current_runs)))
                self._current_runs = []

        elif tag == "li":
            self._flush_text()
            self._list_items.append(ListItem(
                runs=list(self._current_runs),
                level=self._list_level,
            ))
            self._current_runs = []

        elif tag in ("ul", "ol"):
            if self._list_level > 0:
                self._list_level -= 1
            else:
                self._in_list = False
                self.elements.append(ListElement(
                    items=list(self._list_items),
                    ordered=self._list_ordered,
                ))
                self._list_items = []

        elif tag in ("td", "th"):
            self._flush_text()
            self._current_row.append(TableCell(
                runs=list(self._current_runs),
                is_header=(tag == "th" or self._in_header),
            ))
            self._current_runs = []

        elif tag == "tr":
            if self._current_row:
                self._table_rows.append(list(self._current_row))
                self._current_row = []

        elif tag == "table":
            self._in_table = False
            self.elements.append(TableElement(rows=list(self._table_rows)))
            self._table_rows = []

        elif tag == "thead":
            self._in_header = False

        # Pop stack
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
            self._attrs_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_code:
            self._code_buf += data
        else:
            self._text_buf += data

    def handle_comment(self, data: str) -> None:
        data = data.strip()
        if data.lower().startswith("notes:") or data.lower().startswith("note:"):
            self.notes = data.split(":", 1)[1].strip()


def parse_html_slide(html: str, slide_id: str = "slide-01") -> Slide:
    """Parse an HTML string into a single Slide IR.

    Args:
        html: HTML content for a single slide.
        slide_id: ID for the slide.

    Returns:
        Slide IR with elements parsed from HTML.
    """
    parser = _SlideHTMLParser()
    parser.feed(html)

    return Slide(
        id=slide_id,
        elements=parser.elements,
        background=parser.background,
        notes=parser.notes,
        source="html_override",
    )


def load_overrides(overrides_dir: Path) -> dict[str, Slide]:
    """Load all HTML override files from a directory.

    Files should be named slide-{id}.html (e.g., slide-03.html).

    Returns:
        Dict mapping slide IDs to parsed Slide IRs.
    """
    overrides: dict[str, Slide] = {}
    if not overrides_dir.exists():
        return overrides

    for html_file in sorted(overrides_dir.glob("slide-*.html")):
        # Extract slide ID from filename: slide-03.html → slide-03
        slide_id = html_file.stem
        html_content = html_file.read_text(encoding="utf-8")
        slide = parse_html_slide(html_content, slide_id)
        overrides[slide_id] = slide

    return overrides


def apply_overrides(
    slides: list[Slide],
    overrides: dict[str, Slide],
) -> list[Slide]:
    """Replace slides with their HTML overrides where available."""
    result = []
    for slide in slides:
        if slide.id in overrides:
            result.append(overrides[slide.id])
        else:
            result.append(slide)
    return result
