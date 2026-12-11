# Dynamic QR Code Generator

Layanan manajemen **Dynamic QR Code** berbasis **FastAPI** dan **SQLite** yang memisahkan identitas fisik kode QR yang telah dicetak dari URL tujuan akhirnya melalui mekanisme **HTTP 302 Redirect**.

---

## 1. Masalah Bisnis yang Diselesaikan

Pada operasional ritel maupun F&B (seperti buku menu digital di meja kafe atau materi promo), penggunaan **Static QR Code** menyandikan URL tujuan secara permanen ke dalam matriks gambar. Setiap kali tautan menu berubah (misalnya dari Google Drive ke Instagram atau katalog promo baru), seluruh stiker fisik harus dicetak ulang.

| Aspek                   | Static QR Code                                       | Dynamic QR Code (Proyek Ini)                                |
| :---------------------- | :--------------------------------------------------- | :---------------------------------------------------------- |
| **Data di Dalam QR**    | URL tujuan langsung (`https://drive.google.com/...`) | URL perantara tetap (`https://domain/r/{slug}`)             |
| **Perubahan Tujuan**    | Wajib buat & cetak ulang gambar QR baru              | Ubah `target_url` dari dashboard; stiker lama tetap berlaku |
| **Status Tautan**       | Tidak bisa dinonaktifkan sementara                   | Bisa di-toggle aktif/nonaktif dengan halaman fallback       |
| **Analitik Pemindaian** | Tidak ada visibilitas trafik                         | Mencatat jumlah scan & tipe perangkat secara non-blocking   |

---

## 2. Arsitektur Sistem & Skema Database

Aplikasi dibangun dengan pola **Modular Monolith** yang memisahkan lapisan HTTP router, layanan bisnis murni (`services/`), dan persistensi data lokal.

### Alur Eksekusi

```
[PEMILIK (Dashboard Terautentikasi)]
  ├─► POST /api/qr ──────────────► Generate slug unik & simpan target_url ke SQLite
  ├─► GET  /api/qr/{slug}/image ─► Render PNG (error="H") di RAM (BytesIO) ──► Download
  └─► PATCH /api/qr/{slug} ──────► Update target_url atau toggle is_active

[PELANGGAN (Scan Stiker Fisik: https://domain/r/{slug})]
  └─► GET /r/{slug}
        ├─► Cek slug & is_active di SQLite (indexed lookup)
        ├─► BackgroundTasks ──► INSERT log ke scan_logs (non-blocking)
        └─► Return HTTP 302 Found + Cache-Control: no-store ──► Redirect ke target_url

```

### Relasi Tabel SQLite

```
users (id, email, password_hash, created_at)
  └── 1:N ──► qr_links (id, user_id, title, slug [UNIQUE], target_url, is_active, created_at, updated_at)
                └── 1:N ──► scan_logs (id, qr_link_id, scanned_at, device_type)

```

---

## 3. Keputusan Rekayasa Utama (Engineering Decisions)

1. **HTTP `302 Found` + `Cache-Control: no-store` (Bukan `301`):**
   Status `301 Moved Permanently` menginstruksikan browser ponsel untuk menyimpan tujuan pengalihan secara permanen di cache lokal. Jika tujuan QR diubah di kemudian hari, perangkat yang pernah memindai tetap diarahkan ke URL lama. Penggunaan `302 Found` disertai header `Cache-Control: no-store, no-cache, must-revalidate` memastikan setiap pemindaian selalu memeriksa tujuan terbaru ke server.
2. **In-Memory QR Rendering (`io.BytesIO`):**
   Gambar QR Code dirender langsung di memori menggunakan pustaka `segno` dengan tingkat koreksi kesalahan tertinggi (`error="h"`, toleransi kerusakan 30% untuk kebutuhan cetak stiker) dan dikirim melalui `StreamingResponse`. Pendekatan ini mencegah penumpukan file gambar di disk server.
3. **SQLite WAL Mode & Foreign Keys:**
   Setiap koneksi database mengaktifkan `PRAGMA journal_mode=WAL` dan `PRAGMA foreign_keys=ON` melalui event listener SQLAlchemy agar operasi baca pada endpoint publik `/r/{slug}` tidak terblokir oleh penulisan log analitik.
4. **Non-Blocking Analytics via `BackgroundTasks`:**
   Pencatatan riwayat pemindaian dan klasifikasi `User-Agent` (`mobile`, `desktop`, `bot`) dijalankan di latar belakang setelah respons `302` dikirim agar latensi redirect tetap rendah.
5. **Validasi Skema URL Ketat:**
   Input `target_url` divalidasi melalui Pydantic `HttpUrl` sehingga hanya skema `http://` dan `https://` yang diterima, menutup celah _open redirect_ berbahaya (`javascript:`, `data:`, `file:`).

---

## 4. Tech Stack

- **Backend:** Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2.0
- **Database:** SQLite3 (WAL Mode)
- **QR Engine:** `segno`
- **Keamanan:** `pyjwt`, `pwdlib[argon2]`
- **Frontend:** Jinja2 Templates, Vanilla JS (`fetch` API), Tailwind CSS
- **Tooling & Testing:** `uv`, `pytest`, `httpx2`, `ruff`, `pyright`

---

## 5. Instalasi & Menjalankan Lokal

### Prasyarat

- Python 3.12 atau lebih baru
- [`uv`](https://docs.astral.sh/uv/) terpasang di sistem

### Langkah Menjalankan

```
# 1. Clone repositori dan masuk ke direktori proyek
git clone <url-repo-anda>
cd dynamic-qr

# 2. Sinkronisasi dependensi
uv sync

# 3. Jalankan server development
uv run uvicorn src.main:app --reload

```

Buka `http://localhost:8000` di browser untuk mendaftar akun, membuat Dynamic QR pertama, mengunduh file PNG, dan menguji pembaruan URL tujuan secara real-time.

### Konfigurasi Opsional (`.env`)

| Variabel       | Default                 | Keterangan                                            |
| -------------- | ----------------------- | ----------------------------------------------------- |
| `BASE_URL`     | `http://localhost:8000` | Domain publik yang disandikan ke dalam gambar QR      |
| `DATABASE_URL` | `sqlite:///./qr_app.db` | Lokasi file database SQLite                           |
| `SECRET_KEY`   | `dev-secret-key-...`    | Kunci rahasia penandatangan JWT (minimal 32 karakter) |

---

## 6. Pengujian & Audit Kualitas Kode

Seluruh fitur inti—mulai dari rendering byte PNG, isolasi kepemilikan akun, hingga simulasi pergantian tujuan URL via `302`—diverifikasi dengan `pytest`, `ruff`, dan `pyright`:

```
uv run ruff format --check . && uv run ruff check . && uv run pyright && uv run pytest -v
```
