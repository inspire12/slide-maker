"""Intermediate Representation (IR) dataclasses for slides."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class TextRun:
    """A run of text with optional formatting."""
    text: str
    bold: bool = False
    italic: bool = False
    code: bool = False
    color: str | None = None
    font_size: int | None = None
    font_name: str | None = None
    link: str | None = None


@dataclass
class SlideElement:
    """Base for all slide elements."""
    pass


@dataclass
class HeadingElement(SlideElement):
    """Heading text (H1-H6)."""
    level: int  # 1-6
    runs: list[TextRun] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class ParagraphElement(SlideElement):
    """Body text paragraph."""
    runs: list[TextRun] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class CodeBlockElement(SlideElement):
    """Code block with optional language."""
    code: str
    language: str | None = None


@dataclass
class ImageElement(SlideElement):
    """Image reference."""
    src: str  # file path or relative path
    alt: str = ""
    width: int | None = None  # in pixels
    height: int | None = None


@dataclass
class TableCell:
    """A single table cell."""
    runs: list[TextRun] = field(default_factory=list)
    is_header: bool = False

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class TableElement(SlideElement):
    """Table with rows and columns."""
    rows: list[list[TableCell]] = field(default_factory=list)

    @property
    def num_cols(self) -> int:
        return max((len(row) for row in self.rows), default=0)

    @property
    def num_rows(self) -> int:
        return len(self.rows)


@dataclass
class ListItem:
    """A list item, possibly with nested children."""
    runs: list[TextRun] = field(default_factory=list)
    children: list[ListItem] = field(default_factory=list)
    level: int = 0

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class ListElement(SlideElement):
    """Bulleted or numbered list."""
    items: list[ListItem] = field(default_factory=list)
    ordered: bool = False


@dataclass
class Slide:
    """A single slide in the presentation."""
    id: str  # "slide-01"
    elements: list[SlideElement] = field(default_factory=list)
    background: str | None = None  # hex color
    notes: str | None = None  # speaker notes
    source: Literal["markdown", "html_override"] = "markdown"
    layout: str | None = None  # optional layout name for template-based rendering


@dataclass
class PresentationMeta:
    """Presentation-level metadata from frontmatter."""
    title: str = ""
    theme: str = "default"
    template: str | None = None  # path to .pptx template file
    author: str = ""
    date: str = ""
    extra: dict = field(default_factory=dict)


@dataclass
class Presentation:
    """Full presentation IR."""
    meta: PresentationMeta = field(default_factory=PresentationMeta)
    slides: list[Slide] = field(default_factory=list)
