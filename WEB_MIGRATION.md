# MyUkoosAI standalone web app

The existing Streamlit application remains available and has not been replaced.
The standalone web app is a separate FastAPI service served from the same repository.

## Features implemented

- Supabase email/password sign-up and sign-in.
- Google OAuth sign-in through Supabase Auth.
- Persistent browser sessions and automatic refresh via the Supabase JS client.
- Authenticated AI chat through OpenRouter or Bangunweb (server-side API keys).
- Conversation history saved to Supabase with per-user RLS.
- Knowledge base: upload TXT, Markdown, CSV, and JSON text documents (20 KB max each), select up to five documents as context, and delete documents.
- Same-origin API and static frontend, security headers, health endpoint.

## Deploy on Render (free tier)

1. Open Render and choose **New → Blueprint**.
2. Connect the `MyZxkY/myukoosai` GitHub repository and select branch `main`.
3. Render reads `render.yaml` and creates the `myukoosai-web` web service.
4. During setup, provide `AI_MODEL` and `OPENROUTER_API_KEY` as private environment values. If using Bangunweb, set `AI_PROVIDER=bangunweb`, provide `BANGUNWEB_API_KEY`, and remove/ignore the OpenRouter key.
5. Wait for the Render health check at `/api/health` to pass.

The Supabase project URL and publishable key are browser-safe configuration. The
publishable key is intentionally not a service-role key. Never put a Supabase
secret/service-role key or model provider API key in frontend code.

### Supabase Auth configuration (required)

After Render gives the service URL:

1. In Supabase Dashboard → Authentication → URL Configuration, set **Site URL** to the Render URL.
2. Add the exact Render URL (and local development URL if needed) to **Redirect URLs**.
3. In Authentication → Providers, enable Email. Enable Google and configure the Google OAuth client ID/secret if Google login is wanted.
4. In Google Cloud OAuth client settings, add the Supabase callback URL shown in the Supabase Google provider settings as an authorized redirect URI.
5. Test sign-up, email confirmation (if enabled), Google login, logout, and refresh.

Email/password sign-in and sign-up are supported. If email confirmation is enabled in Supabase, new users must confirm their email before logging in.

## Local run

```bash
pip install -r requirements.txt
uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open http://127.0.0.1:8000.

## Server environment

- `SUPABASE_URL`: defaults to the configured project URL.
- `SUPABASE_PUBLISHABLE_KEY`: optional override for the browser-safe publishable key.
- `AI_PROVIDER`: `openrouter` (default) or `bangunweb`.
- `AI_MODEL`: model ID enabled for the selected provider.
- `OPENROUTER_API_KEY` or `BANGUNWEB_API_KEY`: server-only provider credential.
- `AI_BASE_URL`: optional OpenAI-compatible endpoint override.

## API and data security

- Every chat, conversation, and knowledge endpoint validates the Supabase access token with Supabase Auth.
- Database calls use the user's JWT, not a service-role key, so Postgres RLS remains the authorization boundary.
- Conversation and knowledge tables have RLS enabled and owner-only SELECT/INSERT/UPDATE/DELETE policies.
- The API limits chat to 30 messages per request, 12,000 characters per message, and 2,048 generated tokens.
- Knowledge files are text-only and limited to 20,000 characters; up to five selected documents are passed as context.
- The browser client persists sessions and automatically refreshes tokens using the supported Supabase JS v2 client.
- Provider errors are intentionally sanitized and do not reveal API credentials or raw upstream error details.

## Remaining integration and verification

- [x] FastAPI and responsive standalone frontend.
- [x] Supabase email/password and Google OAuth UI.
- [x] Persistent browser session and token refresh.
- [x] Authenticated model chat.
- [x] Supabase-backed conversation history.
- [x] RLS-protected text knowledge base and chat context selection.
- [x] Deployment blueprint and setup guide.
- [ ] Configure the Render service and provider credentials in the hosting dashboard.
- [ ] Add the Render URL to Supabase Auth redirect allowlist and configure Google OAuth credentials.
- [ ] End-to-end test against the deployed service and real provider credentials.
- [ ] Port remaining Streamlit-specific features (advanced model controls, document extraction, image/voice tools, and richer settings).

The standalone service is not yet deployed by this repository change. Render service
creation, provider secrets, and OAuth provider credentials require dashboard access.
Do not remove the existing Streamlit deployment until those steps and live tests pass.
