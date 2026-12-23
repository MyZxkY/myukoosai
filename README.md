# MyUkoosAI

AI workspace multi-provider berbasis Streamlit dengan antarmuka responsif, streaming chat, pengaturan perilaku AI, dan prioritas model gratis OpenRouter.

## Provider

- **Bangunweb.com** — OpenAI-compatible API: `https://router.bangunweb.com/v1`; katalog publik dimuat otomatis dan tersedia fallback gateway.
- **OpenRouter** — API: `https://openrouter.ai/api/v1`; katalog model dimuat melalui API. Pilihan **Auto Free** menggunakan `openrouter/free` dan model gratis ditampilkan lebih dahulu.

## Fitur

- Antarmuka gelap responsif dengan workspace berbasis tab.
- Pilihan provider dan model dari katalog masing-masing.
- OpenRouter Auto Free sebagai pilihan pertama.
- Streaming jawaban AI.
- Pengaturan kreativitas (temperature) dan panjang jawaban.
- System prompt dengan template Asisten Umum, Programmer, Penulis, dan Tutor.
- Riwayat percakapan terpisah per provider selama sesi aktif (belum tersimpan permanen di server).
- Banyak percakapan per provider, pencarian judul, pin, duplikasi, dan hapus per chat.
- Template system prompt bawaan dan template khusus buatan pengguna (selama sesi aktif).
- Cari model, favorit model, dan preferensi model per provider.
- Impor/ekspor percakapan JSON, pemulihan backup banyak chat, serta unduh TXT/Markdown.
- API key hanya dibaca dari Streamlit Secrets/environment.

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

Jangan commit API key atau file `.streamlit/secrets.toml` ke repository.

## Deploy

Hubungkan repository ini ke Streamlit Community Cloud dan pilih `app.py` sebagai main file.
