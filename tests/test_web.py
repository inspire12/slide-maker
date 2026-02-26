"""Tests for the web API."""

import pytest

try:
    from fastapi.testclient import TestClient

    from htmltopptx.web.app import app
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


@pytest.mark.skipif(not HAS_FASTAPI, reason="FastAPI not installed")
class TestWebAPI:
    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_index(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "HTML to PPTX" in resp.text
        assert 'id="fit-width-btn"' in resp.text
        assert "toggleFitWidth()" in resp.text

    def test_preview(self, client):
        resp = client.post("/api/preview", json={
            "markdown": "# Hello\n\nWorld",
            "theme": "default",
        })
        assert resp.status_code == 200
        assert "Hello" in resp.text

    def test_convert(self, client):
        resp = client.post("/api/convert", json={
            "markdown": "# Slide 1\n\nContent\n\n---\n\n# Slide 2",
            "theme": "default",
        })
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith(
            "application/vnd.openxmlformats"
        )
        assert len(resp.content) > 0

    def test_themes(self, client):
        resp = client.get("/api/themes")
        assert resp.status_code == 200
        data = resp.json()
        assert "default" in data["themes"]
        assert "dark" in data["themes"]

    def test_slide_override(self, client):
        resp = client.put("/api/slides/slide-01", json={
            "html": "<h1>Override</h1>",
            "slide_id": "slide-01",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_slide_override_rejects_id_mismatch(self, client):
        resp = client.put("/api/slides/slide-01", json={
            "html": "<h1>Override</h1>",
            "slide_id": "slide-02",
        })
        assert resp.status_code == 400

    def test_slide_override_rejects_empty_html(self, client):
        resp = client.put("/api/slides/slide-01", json={
            "html": "   ",
            "slide_id": "slide-01",
        })
        assert resp.status_code == 400

    def test_remove_override(self, client):
        # First add an override
        client.put("/api/slides/slide-01", json={
            "html": "<h1>Override</h1>",
            "slide_id": "slide-01",
        })
        # Then remove it
        resp = client.delete("/api/slides/slide-01/override")
        assert resp.status_code == 200
