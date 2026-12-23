# MyUkoosAI

Multi-provider AI chat berbasis Streamlit. Pilih provider terlebih dahulu, lalu pilih model dari katalog provider tersebut.

## Provider

- **Bangunweb.com** — OpenAI-compatible API: `https://router.bangunweb.com/v1`. Katalog model publik dimuat otomatis dari `GET /v1/models`; tersedia fallback gateway `https://router-cf.bangunweb.com/v1` untuk permintaan chat.
- **XemaruX.com** — masukkan base URL dan API key resmi dari dashboard/dokumentasi XemaruX melalui Secrets. Aplikasi menggunakan pola endpoint OpenAI-compatible (`/models` dan `/chat/completions`). Integrasi ini baru bisa diuji setelah base URL resmi dan API key tersedia.

## Fitur

- Pilihan provider dan model terpisah.
- Katalog model Bangunweb otomatis, termasuk label tier dan info konteks bila tersedia.
- Input ID model manual jika katalog provider tidak dapat dimuat.
- Streaming jawaban AI.
- Riwayat percakapan terpisah untuk setiap provider.
- Unduh percakapan sebagai file TXT.
- Tombol muat ulang katalog dan hapus percakapan.
- API key disimpan di Streamlit Secrets/environment, tidak ditanam di frontend atau repository.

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
