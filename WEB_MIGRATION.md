# MyUkoosAI web migration

The existing Streamlit application remains the primary deployed app while the
standalone web version is built and verified feature by feature.

## Run the standalone web shell locally

Python 3.11+ is recommended.

```bash
pip install -r requirements.txt
uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open http://127.0.0.1:8000. The liveness endpoint is
http://127.0.0.1:8000/api/health.

For a hosted service, run:

```bash
uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Set provider credentials only as server-side environment variables or platform
secrets. Never put provider keys or Supabase service-role keys in frontend
JavaScript, HTML, or CSS.

## Migration status

- [x] FastAPI application foundation
- [x] Static HTML/CSS/JavaScript shell
- [x] Same-origin static asset serving
- [x] Basic browser security headers
- [x] API health check and automated smoke-level unit tests
- [ ] Supabase JWT verification and user-scoped data access
- [ ] Chat/model provider API with server-side secret handling
- [ ] Conversation history, preferences, memory, and knowledge-base APIs
- [ ] Login, refresh, logout, and session persistence
- [ ] Uploads, voice, image, and remaining workspace features
- [ ] End-to-end tests and production deployment

Do not switch the production URL to this shell until the remaining items are
implemented and verified. The current frontend intentionally does not pretend
that model chat, login, or cloud history are connected.
