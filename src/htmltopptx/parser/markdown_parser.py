"""Markdown to IR parser.

Supports a limited subset of Markdown suitable for slides:
- Frontmatter (YAML-like key: value)
- Slide separators (---)
- Headings (# to ######)
- Paragraphs
- Bullet/numbered lists (with nesting)
- Code blocks (``` with optional language)
- Images (![alt](src))
- Tables (| col | col |)
- Speaker notes (<!-- notes: ... -->)
- Inline formatting: **bold**, *italic*, `code`, [text](url)
"""

from __future__ import annotations

import re
from pathlib import Path

from htmltopptx.models.presentation import (
    CodeBlockElement,
    HeadingElement,
    ImageElement,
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

# Regex patterns
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
_IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")
_UNORDERED_RE = re.compile(r"^(\s*)[-*+]\s+(.+)$")
_ORDERED_RE = re.compile(r"^(\s*)\d+[.)]\s+(.+)$")
_TABLE_ROW_RE = re.compile(r"^\|(.+)\|$")
_TABLE_SEP_RE = re.compile(r"^\|[\s:]*-+[\s:]*(\|[\s:]*-+[\s:]*)*\|$")
_NOTES_RE = re.compile(r"^<!--\s*notes?:\s*(.+?)\s*-->$", re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"^```(\w*)$")
_FRONTMATTER_LINE_RE = re.compile(r"^(\w+)\s*:\s*\"?(.+?)\"?\s*$")

# Inline formatting patterns
_INLINE_PATTERNS = [
    ("bold_italic", re.compile(r"\*\*\*(.+?)\*\*\*")),
    ("bold", re.compile(r"\*\*(.+?)\*\*")),
    ("italic", re.compile(r"\*(.+?)\*")),
    ("code", re.compile(r"`([^`]+)`")),
    ("link", re.compile(r"\[([^\]]+)\]\(([^)]+)\)")),
]


def _parse_inline(text: str) -> list[TextRun]:
    """Parse inline formatting into TextRuns."""
    runs: list[TextRun] = []
    pos = 0

    while pos < len(text):
        earliest_match = None
        earliest_start = len(text)
        earliest_kind = ""

        for kind, pattern in _INLINE_PATTERNS:
            m = pattern.search(text, pos)
            if m and m.start() < earliest_start:
                earliest_match = m
                earliest_start = m.start()
                earliest_kind = kind

        if earliest_match is None:
            if pos < len(text):
                runs.append(TextRun(text=text[pos:]))
            break

        # Text before the match
        if earliest_start > pos:
            runs.append(TextRun(text=text[pos:earliest_start]))

        if earliest_kind == "bold_italic":
            runs.append(TextRun(text=earliest_match.group(1), bold=True, italic=True))
        elif earliest_kind == "bold":
            runs.append(TextRun(text=earliest_match.group(1), bold=True))
        elif earliest_kind == "italic":
            runs.append(TextRun(text=earliest_match.group(1), italic=True))
        elif earliest_kind == "code":
            runs.append(TextRun(text=earliest_match.group(1), code=True))
        elif earliest_kind == "link":
            runs.append(TextRun(
                text=earliest_match.group(1),
                link=earliest_match.group(2),
            ))

        pos = earliest_match.end()

    return runs if runs else [TextRun(text=text)]


def _parse_frontmatter(lines: list[str]) -> tuple[PresentationMeta, int]:
    """Parse YAML-like frontmatter between --- markers.

    Returns (meta, line_index_after_frontmatter).
    """
    meta = PresentationMeta()
    if not lines or lines[0].strip() != "---":
        return meta, 0

    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx == -1:
        return meta, 0

    data: dict[str, str] = {}
    for line in lines[1:end_idx]:
        m = _FRONTMATTER_LINE_RE.match(line.strip())
        if m:
            data[m.group(1).lower()] = m.group(2)

    meta.title = data.get("title", "")
    meta.theme = data.get("theme", "default")
    meta.template = data.get("template")
    meta.author = data.get("author", "")
    meta.date = data.get("date", "")
    for k, v in data.items():
        if k not in ("title", "theme", "template", "author", "date"):
            meta.extra[k] = v

    return meta, end_idx + 1


def _parse_table(lines: list[str]) -> TableElement:
    """Parse markdown table lines into a TableElement."""
    table = TableElement()
    is_first_row = True

    for line in lines:
        if _TABLE_SEP_RE.match(line.strip()):
            continue
        cells_text = [c.strip() for c in line.strip().strip("|").split("|")]
        cells = [
            TableCell(runs=_parse_inline(ct), is_header=is_first_row)
            for ct in cells_text
        ]
        table.rows.append(cells)
        is_first_row = False

    return table


def _parse_list_block(lines: list[str], ordered: bool) -> ListElement:
    """Parse a block of list lines into a ListElement."""
    items: list[ListItem] = []
    stack: list[tuple[int, ListItem]] = []  # (indent_level, item)

    for line in lines:
        if ordered:
            m = _ORDERED_RE.match(line)
        else:
            m = _UNORDERED_RE.match(line)
        if not m:
            continue

        indent = len(m.group(1))
        level = indent // 2
        item = ListItem(runs=_parse_inline(m.group(2)), level=level)

        # Find parent at lower level
        while stack and stack[-1][0] >= level:
            stack.pop()

        if stack:
            stack[-1][1].children.append(item)
        else:
            items.append(item)

        stack.append((level, item))

    return ListElement(items=items, ordered=ordered)


def parse_markdown(source: str, base_dir: Path | None = None) -> Presentation:
    """Parse a markdown string into a Presentation IR.

    Args:
        source: Markdown content string.
        base_dir: Base directory for resolving relative paths.

    Returns:
        Presentation with slides and metadata.
    """
    lines = source.split("\n")
    meta, start_idx = _parse_frontmatter(lines)
    pres = Presentation(meta=meta)

    # Split into slides by ---
    slide_chunks: list[list[str]] = []
    current_chunk: list[str] = []

    for line in lines[start_idx:]:
        if line.strip() == "---":
            if current_chunk:
                slide_chunks.append(current_chunk)
                current_chunk = []
        else:
            current_chunk.append(line)

    if current_chunk:
        slide_chunks.append(current_chunk)

    # Parse each slide chunk
    for idx, chunk in enumerate(slide_chunks):
        slide = _parse_slide_chunk(chunk, idx + 1)
        if slide.elements or slide.notes:
            pres.slides.append(slide)

    return pres


def _parse_slide_chunk(lines: list[str], slide_num: int) -> Slide:
    """Parse a chunk of lines into a single Slide."""
    slide = Slide(id=f"slide-{slide_num:02d}")
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            i += 1
            continue

        # Speaker notes
        notes_m = _NOTES_RE.match(stripped)
        if notes_m:
            slide.notes = notes_m.group(1)
            i += 1
            continue

        # Code block
        code_m = _CODE_FENCE_RE.match(stripped)
        if code_m:
            lang = code_m.group(1) or None
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            slide.elements.append(CodeBlockElement(
                code="\n".join(code_lines),
                language=lang,
            ))
            continue

        # Heading
        heading_m = _HEADING_RE.match(stripped)
        if heading_m:
            level = len(heading_m.group(1))
            runs = _parse_inline(heading_m.group(2))
            slide.elements.append(HeadingElement(level=level, runs=runs))
            i += 1
            continue

        # Image (standalone line)
        img_m = _IMAGE_RE.match(stripped)
        if img_m:
            slide.elements.append(ImageElement(alt=img_m.group(1), src=img_m.group(2)))
            i += 1
            continue

        # Table
        if _TABLE_ROW_RE.match(stripped):
            table_lines = []
            while i < len(lines) and _TABLE_ROW_RE.match(lines[i].strip()):
                table_lines.append(lines[i])
                i += 1
            slide.elements.append(_parse_table(table_lines))
            continue

        # Unordered list
        if _UNORDERED_RE.match(line):
            list_lines = []
            while i < len(lines) and (
                _UNORDERED_RE.match(lines[i]) or (lines[i].strip() == "")
            ):
                if lines[i].strip():
                    list_lines.append(lines[i])
                i += 1
            slide.elements.append(_parse_list_block(list_lines, ordered=False))
            continue

        # Ordered list
        if _ORDERED_RE.match(line):
            list_lines = []
            while i < len(lines) and (
                _ORDERED_RE.match(lines[i]) or (lines[i].strip() == "")
            ):
                if lines[i].strip():
                    list_lines.append(lines[i])
                i += 1
            slide.elements.append(_parse_list_block(list_lines, ordered=True))
            continue

        # Paragraph (default)
        para_lines = []
        while i < len(lines) and lines[i].strip() and not any([
            _HEADING_RE.match(lines[i].strip()),
            _IMAGE_RE.match(lines[i].strip()),
            _CODE_FENCE_RE.match(lines[i].strip()),
            _TABLE_ROW_RE.match(lines[i].strip()),
            _UNORDERED_RE.match(lines[i]),
            _ORDERED_RE.match(lines[i]),
            _NOTES_RE.match(lines[i].strip()),
        ]):
            para_lines.append(lines[i].strip())
            i += 1

        if para_lines:
            text = " ".join(para_lines)
            slide.elements.append(ParagraphElement(runs=_parse_inline(text)))

    return slide
