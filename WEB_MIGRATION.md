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

## Configure the authenticated chat API

Set these values as server-side environment variables in the hosting platform.
Do not commit secrets or place provider keys in browser JavaScript.

- `SUPABASE_URL`: project URL.
- `SUPABASE_PUBLISHABLE_KEY`: Supabase publishable key (or legacy `SUPABASE_ANON_KEY`).
- `AI_PROVIDER`: `openrouter` (default) or `bangunweb`.
- `AI_MODEL`: a model identifier enabled for the selected provider.
- `OPENROUTER_API_KEY` or `BANGUNWEB_API_KEY`: server-side provider key.
- `AI_BASE_URL`: optional override for an OpenAI-compatible provider endpoint.

The `POST /api/chat` endpoint requires an `Authorization: Bearer <Supabase access token>`
header. It validates that token against Supabase Auth before forwarding messages
to the configured provider. The API limits requests to 30 messages, 12,000
characters per message, and 2,048 generated tokens. Provider credentials remain
on the server. The endpoint currently returns a non-streaming response.

Example request (replace the token and use a model configured on the server):

```bash
curl http://127.0.0.1:8000/api/chat \
  -H "Authorization: Bearer YOUR_SUPABASE_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Halo!"}]}'
```

## Migration status

- [x] FastAPI application foundation
- [x] Static HTML/CSS/JavaScript shell
- [x] Same-origin static asset serving and browser security headers
- [x] API health check and automated tests
- [x] Authenticated chat API with Supabase Auth token verification
- [x] Server-side OpenRouter/Bangunweb provider adapter
- [ ] Browser login/session UI and token refresh
- [ ] Connect the frontend composer to the authenticated chat endpoint
- [ ] Conversation history, preferences, memory, and knowledge-base APIs
- [ ] Uploads, voice, image, and remaining workspace features
- [ ] End-to-end tests and production deployment

Do not switch the production URL to this shell until the browser auth flow,
frontend chat integration, remaining features, and production deployment are
implemented and verified. The existing Streamlit app has not been replaced.
