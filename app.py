import os
import streamlit as st
import requests
from openai import OpenAI

st.set_page_config(page_title="MyUkoosAI", page_icon="✦", layout="wide")

PROVIDERS = {
    "Bangunweb.com": {
        "base_url": "https://router.bangunweb.com/v1",
        "key_name": "BANGUNWEB_API_KEY",
    },
    "XemaruX": {
        "base_url": None,
        "key_name": "XEMARUX_API_KEY",
    },
}

def secret(name, default=""):
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:
        return os.getenv(name, default)

def get_models(provider, base_url, api_key):
    if not base_url or not api_key:
        return []
    try:
        response = requests.get(
            base_url.rstrip("/") + "/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        return sorted({item["id"] for item in payload.get("data", []) if item.get("id")})
    except Exception as exc:
        st.warning(f"Gagal memuat daftar model {provider}: {exc}")
        return []

st.markdown("""
<style>
.block-container {max-width: 1050px; padding-top: 2rem;}
[data-testid="stAppViewContainer"] {background: radial-gradient(circle at 15% 0%, #182b48 0, #0b1020 42%, #080b13 100%);}
.hero {padding:1.4rem 1.5rem;border:1px solid #293750;border-radius:20px;background:#101a2bcc;margin-bottom:1rem}
.hero h1 {margin:0;color:#f4f7ff;font-size:2rem}
.hero p {color:#9eacc4;margin:.35rem 0 0}
.stChatMessage {border:1px solid #26334a;border-radius:16px}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>✦ MyUkoosAI</h1><p>Satu ruang chat, banyak provider dan model AI.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.title("Pengaturan AI")
    provider = st.selectbox("Provider", list(PROVIDERS.keys()))
    config = PROVIDERS[provider]
    api_key = secret(config["key_name"])
    if provider == "XemaruX":
        base_url = secret("XEMARUX_BASE_URL")
        st.caption("Base URL XemaruX diambil dari Secrets.")
    else:
        base_url = config["base_url"]
    if not api_key:
        st.warning(f"Isi {config['key_name']} di Streamlit Secrets.")
    if provider == "XemaruX" and not base_url:
        st.warning("Isi XEMARUX_BASE_URL sesuai dokumentasi akun XemaruX.")
    if st.button("Muat ulang daftar model", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

@st.cache_data(ttl=300, show_spinner=False)
def cached_models(provider_name, url, key):
    return get_models(provider_name, url, key)

models = cached_models(provider, base_url or "", api_key) if api_key and base_url else []
if models:
    selected_model = st.selectbox("Model AI", models)
else:
    selected_model = st.text_input("Nama model", value="bw-swift" if provider == "Bangunweb.com" else "", placeholder="Masukkan ID model")
    if api_key and base_url:
        st.info("Daftar model belum tersedia. Kamu tetap bisa memasukkan ID model secara manual.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Tulis pesan untuk AI...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        if not api_key:
            answer = f"API key {config['key_name']} belum diatur di Secrets."
            st.error(answer)
        elif not base_url:
            answer = "Base URL XemaruX belum diatur. Tambahkan XEMARUX_BASE_URL di Secrets."
            st.error(answer)
        elif not selected_model:
            answer = "Pilih atau isi model AI terlebih dahulu."
            st.warning(answer)
        else:
            try:
                client = OpenAI(base_url=base_url.rstrip("/") + "/", api_key=api_key)
                response = client.chat.completions.create(
                    model=selected_model,
                    messages=st.session_state.messages,
                )
                answer = response.choices[0].message.content or "(Model mengembalikan jawaban kosong.)"
                st.markdown(answer)
            except Exception as exc:
                answer = f"Permintaan gagal: {exc}"
                st.error(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})

if st.session_state.messages and st.sidebar.button("Hapus percakapan", use_container_width=True):
    st.session_state.messages = []
    st.rerun()
