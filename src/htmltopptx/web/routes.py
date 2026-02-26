"""API routes for the web UI."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from htmltopptx.config import load_theme
from htmltopptx.parser.html_parser import apply_overrides, parse_html_slide
from htmltopptx.parser.markdown_parser import parse_markdown
from htmltopptx.renderer.html_renderer import render_preview_html
from htmltopptx.renderer.pptx_renderer import render_presentation

router = APIRouter()


class ConvertRequest(BaseModel):
    markdown: str
    theme: str = "default"
    template_path: str | None = None


class PreviewRequest(BaseModel):
    markdown: str
    theme: str = "default"


class SlideUpdateRequest(BaseModel):
    html: str
    slide_id: str


# In-memory state for the current session
_session_state: dict = {
    "markdown": "",
    "overrides": {},  # slide_id → html string
    "theme": "default",
}


def _apply_session_overrides(presentation):
    """Apply in-memory HTML overrides onto a presentation."""
    if not _session_state["overrides"]:
        return presentation

    override_slides = {}
    for sid, html in _session_state["overrides"].items():
        override_slides[sid] = parse_html_slide(html, sid)
    presentation.slides = apply_overrides(presentation.slides, override_slides)
    return presentation


@router.post("/convert")
async def convert_to_pptx(req: ConvertRequest):
    """Convert Markdown to PPTX and return the file."""
    theme_config = load_theme(
        theme_name=req.theme,
        template_path=req.template_path,
    )
    presentation = _apply_session_overrides(parse_markdown(req.markdown))

    # Render to temp file
    tmp = tempfile.NamedTemporaryFile(suffix=".pptx", delete=False)
    tmp.close()
    output_path = Path(tmp.name)
    render_presentation(presentation, theme_config, output_path)

    filename = "slides.pptx"
    if presentation.meta.title:
        safe_title = "".join(
            c for c in presentation.meta.title if c.isalnum() or c in " -_"
        ).strip()
        if safe_title:
            filename = f"{safe_title}.pptx"

    return FileResponse(
        output_path,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=filename,
    )


@router.post("/preview")
async def preview(req: PreviewRequest):
    """Generate HTML preview from Markdown."""
    theme_config = load_theme(theme_name=req.theme)
    presentation = _apply_session_overrides(parse_markdown(req.markdown))

    # Update session state
    _session_state["markdown"] = req.markdown
    _session_state["theme"] = req.theme

    html = render_preview_html(presentation, theme_config)
    return HTMLResponse(content=html)


@router.put("/slides/{slide_id}")
async def update_slide(slide_id: str, req: SlideUpdateRequest):
    """Save an HTML override for a specific slide."""
    if req.slide_id != slide_id:
        raise HTTPException(
            status_code=400,
            detail="slide_id in path and body must match",
        )
    if not req.html.strip():
        raise HTTPException(status_code=400, detail="html must not be empty")

    _session_state["overrides"][slide_id] = req.html
    return {"status": "ok", "slide_id": slide_id}


@router.delete("/slides/{slide_id}/override")
async def remove_override(slide_id: str):
    """Remove an HTML override, reverting to Markdown source."""
    if slide_id in _session_state["overrides"]:
        del _session_state["overrides"][slide_id]
    return {"status": "ok", "slide_id": slide_id}


@router.get("/themes")
async def list_themes():
    """List available built-in themes."""
    from htmltopptx.config import BUILTIN_THEMES
    return {"themes": list(BUILTIN_THEMES.keys())}
