"""Standalone API and static web shell for gradual migration."""
from pathlib import Path

from fastapi import FastAPI, Request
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


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Apply conservative browser security headers to API and frontend responses."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
        "base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
    )
    return response


@app.get("/", include_in_schema=False)
def web_home() -> FileResponse:
    """Serve the standalone frontend shell."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Return a minimal liveness response without exposing deployment secrets."""
    return {"status": "ok", "service": "myukoosai-api", "version": app.version}
