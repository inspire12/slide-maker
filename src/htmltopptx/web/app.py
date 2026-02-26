"""FastAPI web application."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from htmltopptx.web.routes import router

STATIC_DIR = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="HTML to PPTX", version="0.1.0")
    app.include_router(router, prefix="/api")
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def index():
        from fastapi.responses import FileResponse
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
