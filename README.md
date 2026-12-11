# Tugas 2: Data Product — Dashboard Analitik Interaktif

Template repositori tim untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika / Sistem Informasi).

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Tipe Tugas** | Kelompok (2–3 Mahasiswa) |
| **Diumumkan** | Pertemuan 8 (Phase 1); repositori dibagikan Pertemuan 9 |
| **Platform Pengumpulan** | GitHub (fork dari [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026)) & Streamlit Community Cloud |
| **Bobot Penilaian** | 35% dari Nilai Akhir Mata Kuliah |
| **Deadline Final** | Minggu 14 |

---

## Jenis Data

- Data **tabular** (CSV/Parquet), minimal >1 juta baris atau >500 MB, dengan kolom waktu dan kategori/wilayah.
- Data **teks** (ulasan, tweet, berita) boleh, asalkan tiap baris punya metadata (waktu, kategori/wilayah) dan dihitung per dokumen.
- Pemrosesan NLP (sentimen, topik, kata kunci) dilakukan **offline**; dashboard hanya membaca hasilnya dalam Parquet.
- Korpus teks murni tanpa metadata **tidak diterima**.

---

## Tahapan Milestone Pengerjaan (Incremental Milestones)

| Fase | Diberikan | Target Check-in | Deliverable Utama |
|------|:---------:|:---------------:|-------------------|
| **Phase 1: Pitch dan Architecture** | Pertemuan 8 | Pertemuan 10 | Pembentukan tim, fork repositori dan pengisian `identitas.md`, pengajuan proposal topik dan skema arsitektur data di `docs/architecture.md`. |
| **Phase 2: Data Pipeline dan Query Engine** | Pertemuan 10 | Pertemuan 11 | Integrasi DuckDB/Polars backend, skrip ekstraksi data dan caching efisien siap dihubungkan ke Streamlit. |
| **Phase 3: Streamlit UI dan Deploy** | Pertemuan 11 | Pertemuan 12 | Prototype dashboard live di Streamlit Community Cloud, CI hijau di GitHub Actions, pengujian interaktivitas widget dan chart Plotly. |
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video demo 3–5 menit, penyelesaian laporan `README.md`. Presentasi tim bergiliran mulai Minggu 12/13, selesai paling lambat Minggu 14. |

---

## Persiapan GitHub

### 1. Fork Repositori Tugas (oleh satu anggota)

Anggota yang berperan **Repo & Deploy Maintainer** melakukan fork repositori berikut ke akun GitHub-nya. Di repo milik akun pribadi, hanya pemilik yang bisa mengatur *Settings* (branch protection, GitHub Actions), jadi pemilik fork sebaiknya sekaligus Maintainer:

https://github.com/UMM-GURU/tugas2-abd-2026

1. Login ke GitHub dan buka repositori di atas.
2. Klik tombol **Fork** di pojok kanan atas.
3. Hasil fork akan berada di `https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026`.

### 2. Tambahkan Anggota Lain sebagai Collaborator

Pada repositori hasil fork, buka **Settings → Collaborators → Add people**, lalu undang akun GitHub anggota lain. Setiap anggota wajib menerima undangan tersebut agar dapat melakukan push.

### 3. Clone Repositori

Setiap anggota melakukan clone repositori hasil fork milik ketua:

```bash
git clone https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026.git
cd tugas2-abd-2026
```

### 4. Isi `identitas.md`

Isi nama, NIM, dan akun GitHub seluruh anggota pada file [`identitas.md`](identitas.md), lalu commit dan push sebagai commit pertama kelompok:

```bash
git add identitas.md
git commit -m "Isi identitas kelompok"
git push origin main
```

Kontribusi setiap anggota dinilai dari riwayat commit, jadi pastikan akun GitHub yang dicantumkan sama dengan akun yang digunakan untuk commit.

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Setiap anggota memegang **satu peran**, dan peran itulah dasar nilai perorangan (lihat [Penilaian](#penilaian)).

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | [Nama Mahasiswa 1] | **Data Backend** | `src/`, `tests/`, `data/README.md`, dataset di HuggingFace Datasets |
| 2 | [Nama Mahasiswa 2] | **Aplikasi Frontend** | `app.py`, `pages/` (jika ada), `.streamlit/config.toml` |
| 3 | [Nama Mahasiswa 3] | **Repo & Deploy Maintainer** | `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, pengaturan repo dan Streamlit Community Cloud |

Kelompok 2 orang: salah satu anggota merangkap **Repo & Deploy Maintainer**.

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** `https://[nama-app].streamlit.app`
- **Dataset Olahan (HuggingFace Datasets):** `https://huggingface.co/datasets/[username_hf]/[nama_dataset]`
- **Video Demo (3–5 Menit):** `https://youtu.be/[video_id]` atau Google Drive Link

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Akses dashboard di browser melalui: `http://localhost:8501`

### 2. Menjalankan di Lingkungan Docker (bukti reprodusibilitas)
```bash
docker build -t bigdata-dashboard .
docker run -p 8501:8501 bigdata-dashboard
```

---

## Deploy dan CI/CD

Langkah lengkap ada di **[`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)**. Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos + review──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                          │
                                         dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

Streamlit Community Cloud **tidak memakai Docker**: environment dibangun dari `requirements.txt` (dan `packages.txt` untuk paket sistem). `Dockerfile` tetap dipertahankan untuk menjalankan dashboard secara lokal dan dinilai sebagai bukti reprodusibilitas.

---

## Struktur Folder Repositori

```text
.
├── .github/
│   └── workflows/
│       └── lint_check.yml       # CI GitHub Actions: compile, lint, test
├── data/
│   └── README.md                # Petunjuk pengunduhan dataset besar
├── docs/
│   ├── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
│   └── tutorial_deploy.md       # Tutorial deploy & CI/CD (Phase 3)
├── src/
│   └── queries.py               # Modul kueri DuckDB dan transformasi Polars
├── tests/
│   └── test_queries.py          # Test otomatis (pytest), dijalankan CI
├── app.py                       # Skrip utama aplikasi Streamlit
├── Dockerfile                   # Container untuk menjalankan lokal (bukan untuk deploy)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran anggota
├── requirements.txt             # Daftar pustaka Python (juga dipakai Streamlit Community Cloud)
└── README.md                    # Laporan utama proyek tim
```

---

## Penilaian

Nilai Tugas 2 dihitung **per mahasiswa**:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Tanya jawab saat presentasi tentang bagian yang dikerjakan sendiri |

### Produk Tim (40%)

| Kriteria | Bobot | Yang dinilai |
|----------|:-----:|--------------|
| Dashboard live dan berfungsi | 30% | URL Streamlit Community Cloud bisa dibuka, semua filter dan grafik berjalan tanpa error |
| Relevansi dan insight | 30% | Masalah di `docs/architecture.md` terjawab, minimal 5 insight yang didukung data |
| Skala data | 20% | Dataset > 1 juta baris atau > 500 MB, diproses dengan DuckDB/Polars |
| Video demo dan presentasi | 20% | Video 3–5 menit, presentasi tim runtut dan tepat waktu |

### Rubrik Peran (50%)

Setiap kriteria dimulai dari 100 dan dikurangi dengan alasan tertulis, seperti Tugas 1. Bukti diambil dari **commit dan pull request akun GitHub Anda sendiri**. Pekerjaan anggota lain di wilayah peran Anda tidak dihitung untuk Anda; membantu peran lain boleh, tetapi tidak menggantikan pekerjaan di peran sendiri.

**Data Backend**

| Kriteria | Bobot | Yang dinilai |
|----------|:-----:|--------------|
| Akuisisi dan pipeline data | 30% | Skrip unduh dan pembersihan yang bisa dijalankan ulang; output Parquet; data besar tidak di-commit; Parquet olahan diunggah ke HuggingFace Datasets |
| Query engine | 30% | `src/queries.py`: agregasi di DuckDB/Polars (bukan Pandas), filter berparameter (`?`), hanya hasil ringkas yang dikirim ke `app.py` |
| Kualitas data dan test | 25% | Aturan validasi/cleaning; minimal 3 test sendiri di `tests/` yang lolos di CI |
| Dokumentasi data | 15% | `data/README.md` lengkap: sumber, ukuran, skema kolom, cara reproduksi |

**Aplikasi Frontend**

| Kriteria | Bobot | Yang dinilai |
|----------|:-----:|--------------|
| Interaktivitas | 30% | Minimal 3 widget filter yang terhubung ke kueri; hasil kosong ditangani dengan pesan, bukan error |
| Visualisasi | 30% | Minimal 6 grafik Plotly/Altair dengan jenis beragam, judul, label sumbu, dan satuan |
| Performa dan caching | 20% | `@st.cache_data`/`@st.cache_resource` dipakai dengan benar; data mentah tidak dimuat ke memori Streamlit |
| Insight dan tata letak | 20% | Narasi insight di dashboard, KPI, tab/kolom yang rapi |

**Repo & Deploy Maintainer**

| Kriteria | Bobot | Yang dinilai |
|----------|:-----:|--------------|
| Alur kerja Git | 25% | Branch protection di `main`; perubahan masuk lewat PR dengan review; pesan commit bermakna |
| Continuous Integration | 25% | `lint_check.yml` berjalan setiap push/PR, menjadi status check wajib, dan hijau di `main` |
| Deploy | 30% | Aplikasi live dari `main` di Streamlit Community Cloud; rahasia lewat Secrets, tidak di-commit; `Dockerfile` bisa di-build dan dijalankan lokal |
| Dokumentasi dan rilis | 20% | `README.md` laporan lengkap (tautan live, dataset, cara menjalankan, AI disclosure); tag rilis `v1.0` |

Kelompok 2 orang: anggota yang merangkap Maintainer dinilai dengan rata-rata rubrik kedua perannya.

### Aturan Kontribusi

- Anggota **tanpa commit sendiri** di wilayah perannya mendapat nilai peran 0.
- Pekerjaan sebaiknya dicicil per fase; commit sekaligus menjelang deadline mengurangi nilai alur kerja.
- Akun GitHub di `identitas.md` harus sama dengan akun yang dipakai untuk commit, karena kontribusi dihitung dari riwayat commit.

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

Wajib diisi oleh seluruh kelompok:
- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** [Ya / Tidak]
- **Jika Ya, sebutkan alat yang digunakan:** [Sebutkan alat]
- **Komponen mana yang dibantu AI:** [Misal: saran kueri SQL window function, perbaikan CSS layout]
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.
