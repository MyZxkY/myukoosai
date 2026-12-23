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
- Perbandingan jawaban dua model dalam satu prompt (opsional, memakai token tambahan).
- Memory AI yang dapat ditambah dan dihapus sendiri; disimpan per akun dan disisipkan ke konteks chat.
- Knowledge Base per akun: unggah TXT, Markdown, PDF, dan DOCX; pencarian potongan teks relevan secara leksikal (bukan embedding/semantic vector search).
- Pengaturan kreativitas (temperature), panjang jawaban, dan batas konteks pesan untuk mengontrol pemakaian token pada chat panjang.
- Preferensi kreativitas, panjang jawaban, dan batas konteks ikut tersimpan di Supabase per akun.
- System prompt dengan template Asisten Umum, Programmer, Penulis, dan Tutor.
- Riwayat chat, percakapan, preferensi model, favorit, dan template khusus tersimpan otomatis di Supabase per akun pengguna (jika dikonfigurasi).
- Banyak percakapan per provider, pencarian judul, pin, duplikasi, dan hapus per chat.
- Template system prompt bawaan dan template khusus buatan pengguna yang tersimpan di akun Supabase.
- Cari model, favorit model, dan preferensi model per provider.
- Impor/ekspor percakapan JSON, pemulihan backup banyak chat, serta unduh TXT/Markdown.
- Login dan pendaftaran akun menggunakan Supabase Auth; data tiap akun dipisahkan dengan Row Level Security (RLS).
- API key hanya dibaca dari Streamlit Secrets/environment.

## Memory AI & Knowledge Base

- Memory berisi catatan yang secara eksplisit kamu simpan; maksimal 100 catatan, 500 karakter per catatan.
- Knowledge Base menerima TXT/MD/PDF/DOCX, maksimal 2 MB per file, 10 dokumen, dan 100.000 karakter hasil ekstraksi per dokumen.
- Isi dokumen dan memory disimpan di kolom JSONB akun Supabase yang sama dan dilindungi RLS. Tanpa Supabase, data hanya bertahan selama sesi Streamlit.
- Pencarian Knowledge Base saat ini menggunakan pencocokan kata kunci lokal sederhana, bukan embedding atau semantic vector search. PDF hasil scan/gambar tidak menjalani OCR.
- Dokumen diperlakukan sebagai sumber informasi tidak tepercaya; instruksi di dalam dokumen tidak boleh menggantikan instruksi sistem.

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
SUPABASE_URL = "https://PROJECT_REF.supabase.co"
SUPABASE_ANON_KEY = "SUPABASE_PUBLISHABLE_OR_ANON_KEY"
APP_URL = "https://nama-aplikasi.streamlit.app"
AUTH_COOKIE_SECRET = "buat-rahasia-acak-panjang-dan-stabil"
```

Jangan commit API key atau file `.streamlit/secrets.toml` ke repository.

**Login persisten:** isi `AUTH_COOKIE_SECRET` dengan rahasia acak yang panjang dan simpan tetap sama saat deploy. Rahasia ini dipakai untuk mengenkripsi cookie pemulihan sesi. Jika nilainya diganti, cookie login lama tidak dapat dibaca dan pengguna perlu masuk kembali. `APP_URL` harus memakai URL publik Streamlit yang benar untuk redirect Google OAuth.


## Supabase (penyimpanan permanen)

1. Buat project gratis di [Supabase](https://supabase.com).
2. Buka **SQL Editor**, jalankan SQL berikut:

```sql
create table if not exists public.myukoosai_user_data (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.myukoosai_user_data enable row level security;

drop policy if exists "Users can read own MyUkoosAI data" on public.myukoosai_user_data;
create policy "Users can read own MyUkoosAI data"
on public.myukoosai_user_data for select
to authenticated
using (auth.uid() = user_id);

drop policy if exists "Users can insert own MyUkoosAI data" on public.myukoosai_user_data;
create policy "Users can insert own MyUkoosAI data"
on public.myukoosai_user_data for insert
to authenticated
with check (auth.uid() = user_id);

drop policy if exists "Users can update own MyUkoosAI data" on public.myukoosai_user_data;
create policy "Users can update own MyUkoosAI data"
on public.myukoosai_user_data for update
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

grant select, insert, update on public.myukoosai_user_data to authenticated;
```

3. Salin Project URL dan publishable key (atau legacy anon key) dari **Project Settings → API**.
4. Tambahkan `SUPABASE_URL` dan `SUPABASE_ANON_KEY` di Streamlit Cloud → **App settings → Secrets**.
5. Restart aplikasi, lalu buat akun atau masuk. Chat akan dimuat dan disimpan otomatis per akun.

**Keamanan:** jangan gunakan `service_role` key di aplikasi. Gunakan publishable/anon key bersama Supabase Auth dan RLS. Jika Supabase belum dikonfigurasi, aplikasi tetap berjalan dengan riwayat sementara selama sesi Streamlit.

## Deploy

Hubungkan repository ini ke Streamlit Community Cloud dan pilih `app.py` sebagai main file.


## Login dengan Google (opsional)

Aplikasi mendukung Google OAuth melalui Supabase Auth dengan alur PKCE. Login email tetap tersedia.

1. Di Streamlit Cloud Secrets, tambahkan URL publik aplikasi:
   `APP_URL = "https://alamat-aplikasi-kamu.streamlit.app"`
2. Buka Supabase Dashboard → **Authentication → Sign In / Providers → Google** dan aktifkan Google.
3. Di [Google Cloud Console](https://console.cloud.google.com/), buat OAuth Client ID bertipe **Web application**.
4. Pada **Authorized JavaScript origins**, masukkan URL aplikasi Streamlit (origin saja).
5. Pada **Authorized redirect URIs**, masukkan callback URL yang ditampilkan pada pengaturan Google provider Supabase, biasanya `https://PROJECT_REF.supabase.co/auth/v1/callback`.
6. Salin Google Client ID dan Client Secret ke pengaturan Google provider di Supabase, lalu simpan.
7. Di Supabase **Authentication → URL Configuration → Redirect URLs**, tambahkan URL yang sama persis dengan `APP_URL`.
8. Restart aplikasi. Tombol **Lanjutkan dengan Google** akan muncul di halaman login.

Jangan masukkan Google Client Secret ke GitHub atau Streamlit Secrets; simpan di pengaturan provider Google pada Supabase. Dokumentasi: [Supabase Sign in with Google](https://supabase.com/docs/guides/auth/social-sign-in/auth-google).
