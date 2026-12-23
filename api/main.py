"""Standalone API and static web shell for gradual migration."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(
    title="MyUkoosAI API",
    description="Backend API for the MyUkoosAI web interface.",
    version="0.1.0",
)

# Static assets are served by the same origin to avoid unnecessary CORS setup.
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.get("/", include_in_schema=False)
def web_home() -> FileResponse:
    """Serve the standalone frontend shell."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Return a minimal liveness response without exposing deployment secrets."""
    return {"status": "ok", "service": "myukoosai-api", "version": app.version}
