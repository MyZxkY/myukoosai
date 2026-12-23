"""Standalone API and static web shell for gradual migration."""
import os
from pathlib import Path
from typing import Literal

import requests
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
app = FastAPI(title="MyUkoosAI API", description="Backend API for MyUkoosAI.", version="0.2.0")
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
    )
    return response


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    model: str | None = Field(default=None, max_length=120)


def verify_supabase_access_token(authorization: str | None = Header(default=None)) -> dict:
    """Ask Supabase Auth to validate the bearer token; do not trust client claims."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Silakan login terlebih dahulu.")
    project_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    api_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
    if not project_url or not api_key:
        raise HTTPException(status_code=503, detail="Konfigurasi autentikasi server belum lengkap.")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Sesi login tidak valid.")
    try:
        response = requests.get(
            f"{project_url}/auth/v1/user",
            headers={"apikey": api_key, "Authorization": f"Bearer {token}"},
            timeout=8,
        )
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Layanan autentikasi sementara tidak tersedia.")
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Sesi login tidak valid atau kedaluwarsa.")
    user = response.json()
    if not isinstance(user, dict) or not user.get("id"):
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak dapat diverifikasi.")
    return user


def create_ai_reply(messages: list[ChatMessage], requested_model: str | None = None) -> dict:
    """Call an OpenAI-compatible provider with credentials kept on the server."""
    provider = os.getenv("AI_PROVIDER", "openrouter").strip().lower()
    providers = {
        "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
        "bangunweb": ("BANGUNWEB_API_KEY", "https://router.bangunweb.com/v1"),
    }
    if provider not in providers:
        raise HTTPException(status_code=503, detail="Provider AI server tidak didukung.")
    key_name, default_url = providers[provider]
    api_key = os.getenv(key_name)
    model = requested_model or os.getenv("AI_MODEL")
    if not api_key or not model:
        raise HTTPException(status_code=503, detail="Provider AI belum dikonfigurasi di server.")
    try:
        client = OpenAI(api_key=api_key, base_url=os.getenv("AI_BASE_URL", default_url), timeout=45, max_retries=1)
        result = client.chat.completions.create(
            model=model,
            messages=[message.model_dump() for message in messages],
            max_tokens=2048,
        )
        answer = result.choices[0].message.content
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Provider AI gagal memproses permintaan.")
    if not isinstance(answer, str) or not answer.strip():
        raise HTTPException(status_code=502, detail="Provider AI tidak mengembalikan jawaban.")
    return {"role": "assistant", "content": answer}


@app.get("/", include_in_schema=False)
def web_home() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "myukoosai-api", "version": app.version}


@app.post("/api/chat", tags=["chat"])
def chat_endpoint(payload: ChatRequest, user: dict = Depends(verify_supabase_access_token)) -> dict:
    reply = create_ai_reply(payload.messages, payload.model)
    return {"user_id": user["id"], "message": reply}
