# MyUkoosAI

Multi-provider AI chat berbasis Streamlit. Pilih provider terlebih dahulu, lalu pilih model dari katalog provider tersebut.

## Provider

- **Bangunweb.com** — OpenAI-compatible API: `https://router.bangunweb.com/v1`. Katalog model publik dimuat otomatis dari `GET /v1/models`; tersedia fallback gateway `https://router-cf.bangunweb.com/v1` untuk permintaan chat.
- **OpenRouter** — API: `https://openrouter.ai/api/v1`. Katalog model dimuat dari endpoint `/models` menggunakan API key OpenRouter. Pilih model dari daftar yang tersedia atau masukkan ID model secara manual.

## Fitur

- Pilihan provider dan model terpisah.
- Katalog model Bangunweb dan OpenRouter.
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
OPENROUTER_API_KEY = "..."
```

Jangan commit file `.streamlit/secrets.toml` atau membagikan API key. File contoh tersedia di `.streamlit/secrets.toml.example`.

## Deploy

Hubungkan repository ini ke Streamlit Community Cloud dan pilih `app.py` sebagai main file.
