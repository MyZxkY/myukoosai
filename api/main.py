"""Standalone API foundation for the gradual Streamlit-to-web migration.

This module is intentionally additive: the existing Streamlit app remains the
production entry point until equivalent features and authentication are tested.
"""
from fastapi import FastAPI

app = FastAPI(
    title="MyUkoosAI API",
    description="Backend API for the MyUkoosAI web interface.",
    version="0.1.0",
)


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Return a minimal liveness response without exposing deployment secrets."""
    return {"status": "ok", "service": "myukoosai-api", "version": app.version}
