# MyUkoosAI

Multi-provider AI chat berbasis Streamlit. Pengguna dapat memilih provider dan model secara terpisah.

## Provider

- **Bangunweb.com** — OpenAI-compatible API di `https://router.bangunweb.com/v1`. Daftar model dibaca dari `GET /models`.
- **XemaruX** — base URL dan API key diatur melalui Secrets. Daftar model dibaca dari endpoint OpenAI-compatible `GET /models`.

> Endpoint XemaruX belum dapat diverifikasi dari dokumentasi publik yang tersedia. Isi `XEMARUX_BASE_URL` menggunakan base URL resmi dari dashboard/dokumentasi XemaruX; jangan menebak endpoint.

## Jalankan lokal

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Secrets

Atur di Streamlit Cloud → App settings → Secrets:

```toml
BANGUNWEB_API_KEY = "..."
XEMARUX_API_KEY = "..."
XEMARUX_BASE_URL = "https://base-url-resmi-xemarux/v1"
```

Jangan commit file `.streamlit/secrets.toml` atau membagikan API key. File contoh tersedia di `.streamlit/secrets.toml.example`.

## Deploy

Hubungkan repository ini ke Streamlit Community Cloud dan pilih `app.py` sebagai main file.
