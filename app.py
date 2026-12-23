import os
from typing import Any

import requests
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="MyUkoosAI", page_icon="✦", layout="wide")

PROVIDERS = {
    "Bangunweb.com": {
        "base_url": "https://router.bangunweb.com/v1",
        "fallback_url": "https://router-cf.bangunweb.com/v1",
        "key_name": "BANGUNWEB_API_KEY",
        "public_models": True,
    },
    "OpenRouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "fallback_url": None,
        "key_name": "OPENROUTER_API_KEY",
        "public_models": False,
    },
}


def secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, os.getenv(name, default))
    except Exception:
        value = os.getenv(name, default)
    return str(value or "").strip()


def models_endpoint(base_url: str) -> str:
    return base_url.rstrip("/") + "/models"


@st.cache_data(ttl=300, show_spinner=False)
def load_bangunweb_models(base_url: str) -> list[dict[str, Any]]:
    # Model catalog is public. API keys are deliberately excluded from cache keys.
    response = requests.get(models_endpoint(base_url), timeout=15)
    response.raise_for_status()
    payload = response.json()
    items = payload.get("data", []) if isinstance(payload, dict) else []
    return [
        {
            "id": item["id"],
            "name": item.get("display_name") or item["id"],
            "tier": (item.get("bangunweb") or {}).get("tier", ""),
            "context": item.get("context_length"),
        }
        for item in items
        if isinstance(item, dict) and item.get("id")
    ]


def fetch_provider_models(base_url: str, api_key: str) -> list[dict[str, Any]]:
    response = requests.get(
        models_endpoint(base_url),
        headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    items = payload.get("data", []) if isinstance(payload, dict) else []
    return [
        {"id": item["id"], "name": item.get("name") or item.get("id")}
        for item in items
        if isinstance(item, dict) and item.get("id")
    ]


def get_model_catalog(provider: str, base_url: str, api_key: str) -> list[dict[str, Any]]:
    if provider == "Bangunweb.com":
        return load_bangunweb_models(base_url)
    if not base_url:
        return []
    return fetch_provider_models(base_url, api_key)


def chat_completion(provider: str, base_url: str, api_key: str, model: str, messages: list[dict]):
    urls = [base_url]
    fallback = PROVIDERS[provider].get("fallback_url")
    if fallback and fallback not in urls:
        urls.append(fallback)
    last_error = None
    for index, url in enumerate(urls):
        try:
            normalized = url.rstrip("/")
            if not normalized.endswith("/v1"):
                normalized += "/v1"
            client = OpenAI(base_url=normalized + "/", api_key=api_key, timeout=90, max_retries=0)
            return client.chat.completions.create(model=model, messages=messages, stream=True)
        except Exception as exc:
            last_error = exc
            if index == len(urls) - 1:
                raise
    raise last_error


st.markdown("""
<style>
.block-container {max-width:1080px;padding-top:1.5rem;padding-bottom:3rem}
[data-testid="stAppViewContainer"] {background:radial-gradient(circle at 12% 0%,#172943 0,#0b1020 42%,#080b13 100%)}
.hero {padding:1.35rem 1.5rem;border:1px solid #293750;border-radius:20px;background:linear-gradient(120deg,#111d31ee,#101725cc);margin-bottom:1rem}
.hero h1 {margin:0;color:#f4f7ff;font-size:2rem;letter-spacing:-.04em}
.hero p {color:#aab8ce;margin:.35rem 0 0}
.stChatMessage {border:1px solid #26334a;border-radius:16px;background:#10182788}
div[data-testid="stSidebar"] {background:#0b1220}
div[data-testid="stMetric"] {background:#101a2b;border:1px solid #26334a;padding:12px;border-radius:12px}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="hero"><h1>✦ MyUkoosAI</h1><p>Satu workspace chat untuk memilih provider dan model AI secara terpisah.</p></div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("Pengaturan")
    provider = st.selectbox("Provider", list(PROVIDERS.keys()))
    config = PROVIDERS[provider]
    api_key = secret(config["key_name"])
    base_url = config["base_url"]
    if provider == "Bangunweb.com":
        st.caption("Katalog model Bangunweb dapat dibaca tanpa API key.")
    else:
        st.caption("OpenRouter · Auto Free diprioritaskan agar otomatis memilih model gratis.")
    if not api_key:
        st.warning(f"Tambahkan {config['key_name']} di Streamlit Secrets untuk mengirim chat.")
    if st.button("↻ Muat ulang model", use_container_width=True):
        load_bangunweb_models.clear()
        st.rerun()

if "provider_chats" not in st.session_state:
    st.session_state.provider_chats = {}
messages = st.session_state.provider_chats.setdefault(provider, [])

catalog = []
catalog_error = None
if base_url:
    try:
        with st.spinner("Memuat katalog model..."):
            catalog = get_model_catalog(provider, base_url, api_key)
    except Exception as exc:
        catalog_error = str(exc)

left, right = st.columns([3, 1])
with left:
    if catalog:
        if provider == "OpenRouter":
            free_models = [item for item in catalog if item["id"].endswith(":free")]
            paid_models = [item for item in catalog if not item["id"].endswith(":free")]
            labels = {"✨ Auto Free · openrouter/free": "openrouter/free"}
            labels.update({
                f"🆓 {item['name']} · {item['id']}": item["id"]
                for item in sorted(free_models, key=lambda model: model["id"].lower())
            })
            labels.update({
                f"{item['name']} · {item['id']}": item["id"]
                for item in sorted(paid_models, key=lambda model: model["id"].lower())
            })
            selected_label = st.selectbox("Model AI", list(labels.keys()), index=0)
        else:
            labels = {f"{item['name']} · {item['id']}": item["id"] for item in catalog}
            selected_label = st.selectbox("Model AI", list(labels.keys()))
        selected_model = labels[selected_label]
    else:
        selected_model = st.text_input(
            "ID model",
            value="bw-swift" if provider == "Bangunweb.com" else "openrouter/free",
            placeholder="Masukkan ID model",
        )
with right:
    st.metric("Model tersedia", len(catalog) if catalog else "—")

if catalog_error:
    st.info(f"Katalog model belum bisa dimuat: {catalog_error}. ID model tetap bisa diisi manual.")
if catalog and provider == "Bangunweb.com":
    info = next((item for item in catalog if item["id"] == selected_model), {})
    metadata = []
    if info.get("tier"):
        metadata.append(f"Tier: {info['tier']}")
    if info.get("context"):
        metadata.append(f"Konteks: {info['context']:,} token")
    if metadata:
        st.caption(" · ".join(metadata))

for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Tulis pesan untuk MyUkoosAI...")
if prompt:
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        if not api_key:
            answer = f"API key {config['key_name']} belum diatur di Secrets."
            st.error(answer)
        elif not selected_model:
            answer = "Isi atau pilih ID model terlebih dahulu."
            st.warning(answer)
        else:
            try:
                stream = chat_completion(provider, base_url, api_key, selected_model, messages)
                answer = st.write_stream(
                    chunk.choices[0].delta.content
                    for chunk in stream
                    if chunk.choices and chunk.choices[0].delta.content
                )
                answer = answer or "(Model mengembalikan jawaban kosong.)"
            except Exception as exc:
                answer = f"Permintaan gagal: {exc}"
                st.error(answer)
    messages.append({"role": "assistant", "content": answer})

with st.sidebar:
    if messages:
        transcript = "\n\n".join(
            f"{'Kamu' if item['role'] == 'user' else 'MyUkoosAI'}: {item['content']}"
            for item in messages
        )
        st.download_button(
            "Unduh percakapan (.txt)",
            transcript,
            file_name=f"myukoosai-{provider.lower().replace('.', '').replace(' ', '-')}.txt",
            mime="text/plain",
            use_container_width=True,
        )
        if st.button("Hapus percakapan provider ini", use_container_width=True):
            st.session_state.provider_chats[provider] = []
            st.rerun()
