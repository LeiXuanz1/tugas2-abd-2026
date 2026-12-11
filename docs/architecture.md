# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Segitiga Kotak  
**Topik / Judul Produk Data:** **PantauKemarau**: Dashboard Anomali Hujan dan Kekeringan Agroklimat Indonesia 2016–2025

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah

Pertanian Indonesia sebagian besar masih bergantung pada hujan. Kapan mulai tanam, apakah pompa dan irigasi perlu disiagakan, dan wilayah mana yang perlu status siaga kekeringan, semuanya bergantung pada satu pertanyaan: **apakah musim ini lebih kering atau lebih basah dari biasanya, dan di mana?**

Data iklim harian untuk seluruh Indonesia tersedia terbuka, tetapi bentuknya 2,2 juta baris angka per titik per hari. Pengambil keputusan di daerah tidak membutuhkan angka mentah itu. Mereka membutuhkan **perbandingan terhadap kondisi biasanya**, pada wilayah yang mereka kelola (pulau atau provinsi), dan dalam konteks dua pemicu terbesarnya: **ENSO** (El Niño / La Niña di Samudra Pasifik) dan **Indian Ocean Dipole / IOD** (di Samudra Hindia). Isu ini sedang aktual: menurut Biro Meteorologi Australia (BoM), El Niño kuat sedang berlangsung pada akhir 2026, dan IOD positif kemungkinan sedang berkembang.

**Pertanyaan analitik:** Bagaimana menyajikan 2,2 juta observasi harian sehingga analis daerah dapat melihat, dalam hitungan detik, wilayah mana yang sedang lebih kering dari biasanya dan apakah hal itu terkait El Niño atau IOD positif?

Profiling awal (Bagian 2.1) sudah menunjukkan sinyal yang kuat. Tabel berikut berisi rata-rata total hujan Agustus–Oktober per titik grid, dalam mm:

| Tahun | Nasional | Kalimantan | Sumatera | Jawa | % titik-hari dalam periode kering ≥ 30 hari |
|---|---:|---:|---:|---:|---:|
| 2016 | 847 | 817 | 681 | 769 | 0,0 |
| 2017 | 778 | 760 | 731 | 276 | 1,6 |
| 2018 | 606 | 604 | 704 | 96 | 2,5 |
| **2019 (IOD positif ekstrem)** | **467** | 442 | 446 | **46** | **5,4** |
| 2020 | 770 | 801 | 656 | 341 | 1,0 |
| 2021 | 853 | 889 | 775 | 335 | 0,5 |
| **2022 (La Niña)** | **905** | 1004 | 880 | **610** | 0,1 |
| **2023 (El Niño + IOD positif)** | **506** | 519 | 535 | **58** | **3,5** |
| 2024 | 690 | 685 | 661 | 193 | 1,1 |
| 2025 | 817 | 784 | 641 | 565 | 0,3 |

Pada kemarau 2019 (IOD positif ekstrem) dan 2023 (El Niño disertai IOD positif), total hujan Agustus–Oktober di Jawa hanya 46–58 mm, sekitar 10–13 kali lebih kering dibanding 2022 (La Niña, 610 mm). Kasus 2019 penting: ENSO saat itu **netral**, sehingga kemarau terparah di data ini tidak dapat dijelaskan oleh El Niño saja. Karena itu dashboard memakai dua indeks, ONI untuk ENSO dan DMI untuk IOD. Tujuannya agar pola semacam ini dapat ditelusuri sendiri oleh pengguna untuk wilayah dan periode mana pun.

*Catatan: "Jawa" = 43 titik grid di Banten, Jawa Barat, Jawa Tengah, DIY, dan Jawa Timur (DKI Jakarta tidak memiliki titik grid). Label tahun mengacu pada kondisi Agustus–Oktober.*

### 1.2 Target Pengguna (Target Audience)

| Pengguna | Keputusan yang didukung |
|----------|-------------------------|
| **Analis Dinas Pertanian / penyuluh tingkat provinsi** (pengguna utama) | Menilai apakah musim berjalan lebih kering dari biasanya, sebagai dasar saran jadwal tanam dan prioritas bantuan pompa atau irigasi. |
| Analis BPBD (bidang kekeringan) | Mengidentifikasi wilayah dengan periode kering terpanjang untuk penetapan siaga darurat kekeringan. |
| Peneliti / mahasiswa / jurnalis data | Menelusuri hubungan ENSO dan IOD dengan hujan per wilayah, serta mengunduh ringkasan agregat. |

### 1.3 Nilai Tambah & Wawasan Utama

1. **Anomali, bukan angka mentah.** Setiap metrik dibandingkan dengan rata-rata bulan yang sama pada periode 2016–2025 (persen dari rata-rata dan skor-z).
2. **Konteks ENSO dan IOD.** Indeks ONI (ENSO) dan DMI (IOD) ditampilkan berdampingan dengan anomali hujan, termasuk korelasi dengan jeda waktu 0–6 bulan per pulau. Dengan begitu pengguna dapat melihat pemicu mana yang lebih berperan di wilayahnya.
3. **Kekeringan berkepanjangan.** Fokus pada panjang periode kering berturut-turut dan neraca air 30 hari (hujan dikurangi penguapan), yang lebih relevan bagi tanaman dibanding total hujan saja.
4. **Peringatan dini.** Model prakiraan sifat hujan bulan depan per provinsi (Bawah / Normal / Atas Normal) yang dievaluasi terhadap baseline sederhana (Bagian 4.4).
5. **Jujur soal keterbatasan.** Provinsi dengan sedikit titik grid diberi tanda, dan sifat data sebagai hasil model (bukan observasi stasiun) dijelaskan di dashboard.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Nationwide Agroclimatic Dataset for Indonesia (versi 3) |
| **Sumber Resmi** | Mendeley Data, DOI [10.17632/3pfbdbzfff.3](https://doi.org/10.17632/3pfbdbzfff.3). Lisensi CC BY 4.0. Data asal: Open-Meteo Historical Weather API (reanalisis ERA5-Seamless). |
| **Format Awal** | Parquet (10 file tahunan) + CSV (metadata) |
| **Ukuran Data** | **2.235.636 baris**. Sumber pipeline: 10 file `agroclimate_<tahun>.parquet` (± 1,5 MB per file, 6 variabel cuaca). Pembanding: `agroclimate_with_indicators.parquet` (60 MB, 23 kolom). |
| **Dimensi Waktu** | Harian, 1 Januari 2016 – 31 Desember 2025 (3.653 hari) |
| **Dimensi Wilayah** | 612 titik grid daratan, resolusi 0,5° (± 55 km), dipetakan ke 37 provinsi dan 7 kelompok pulau |
| **Fitur / Kolom Kunci** | `grid_id`, `date`, `precipitation_sum`, `temperature_2m_mean/max/min`, `relative_humidity_2m_mean`, `et0_fao_evapotranspiration` |

**Data pendukung:**

| Data | Sumber | Ukuran | Kegunaan |
|------|--------|--------|----------|
| `grid_points_enriched.csv` | Bagian dari dataset | 612 baris | Tabel referensi: provinsi, pulau, ketinggian tiap titik |
| `indicator_definitions.csv` | Bagian dari dataset | 12 baris | Definisi indikator, dipakai untuk teks bantuan di dashboard |
| Oceanic Niño Index (ONI) bulanan | NOAA Climate Prediction Center | 120 baris | Indeks ENSO: overlay dan korelasi El Niño/La Niña |
| Dipole Mode Index (DMI) bulanan | NOAA Climate Prediction Center (ERSSTv5) | 120 baris | Indeks IOD: selisih anomali suhu laut Samudra Hindia barat dan timur; ambang IOD positif/negatif ±0,4 °C |

### 2.1 Hasil Profiling Awal (DuckDB `DESCRIBE` / `SUMMARIZE`)

| Pemeriksaan | Hasil |
|-------------|-------|
| Kelengkapan | 612 titik × 3.653 hari = 2.235.636 baris; setiap titik lengkap setiap hari; 0% nilai kosong. Tidak ada celah waktu, sehingga grid waktu lengkap dan interpolasi tidak diperlukan. Kelengkapan tetap divalidasi di pipeline. |
| Duplikat `grid_id + date` | 0 |
| File mentah vs file olahan | Nilai 6 variabel cuaca di 10 file tahunan identik dengan file olahan (0 baris berbeda) |
| Kebenaran indikator resmi | `rainfall_7d` dan `rainfall_90d` dihitung ulang dari `precipitation_sum`; cocok 100% |
| Rentang nilai | Hujan harian 0–460 mm; suhu rata-rata 4,0–32,1 °C (4 °C di titik 4.134 m, Papua Tengah, masih wajar) |

**Masalah kualitas yang ditemukan dan penanganannya di pipeline:**

| # | Masalah | Bukti | Penanganan |
|---|---------|-------|------------|
| 1 | **Suhu maksimum tidak wajar** (artefak model di pesisir) | Maks 47,5 °C (Kaltim, 10 Apr 2025) saat suhu rata-rata 27,8 °C; 21 baris > 40 °C, semuanya lolos QC bawaan | Aturan kualitas: `tmax − tmean > 12 °C` (121 baris; 99,9% data di bawah 7,6 °C) → nilai masuk **karantina `ditolak/`** beserta alasannya; di lapisan bersih `tmax` = NULL |
| 2 | **Bias awal data**: indikator bergulir di awal 2016 dihitung dari jendela yang belum penuh | `rainfall_90d` = `rainfall_30d` pada 15 Jan 2016 | Kolom `flag_warmup` untuk tanggal < 30 Mar 2016; indikator 90 hari = NULL pada periode itu |
| 3 | **Cakupan provinsi tidak merata**; DKI Jakarta tidak ada | DIY 1 titik; Bali, Banten 2; Kep. Riau 3; Kalbar dan Kalteng 48 | Kolom `n_titik` dan `cakupan_rendah` (n_titik < 5) di tabel referensi; perbandingan utama per pulau |
| 4 | **Label pulau salah** | 2 titik Kep. Aru (Prov. Maluku) berlabel "Papua" | Tabel referensi pulau dibangun dari provinsi, bukan dari kolom asli |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

Pendekatan **ELT berlapis**: data mentah dimuat apa adanya, lalu ditransformasi dengan SQL di DuckDB. Hasilnya adalah lapisan **raw → bersih (+ ditolak) → agregat**. Parquet hasil olahan dipublikasikan di **HuggingFace Datasets**, dan dashboard di-deploy ke **Streamlit Community Cloud** (memori ± 1 GB, tanpa Docker) yang membaca data langsung lewat `hf://`. Dashboard **hanya membaca lapisan agregat**, ditambah lapisan bersih untuk drill-down satu titik grid. Setiap tahun diproses sebagai **satu partisi utuh**.

```mermaid
flowchart LR
    subgraph SRC["Sumber"]
        A1["10 file tahunan<br/>agroclimate_YYYY.parquet<br/>mirror di HF Datasets"]
        A2["grid_points_enriched.csv"]
        A3["ONI + DMI bulanan<br/>NOAA CPC"]
    end

    subgraph PIPE["src/pipeline.py — CLI, dijalankan lokal atau di GitHub Actions"]
        B["RAW / bronze<br/>raw/tahun=YYYY/<br/>apa adanya + _file_sumber, _dimuat_pada"]
        V{"Validasi skema<br/>kolom wajib ada?<br/>gagal: exit 2"}
        T["TRANSFORM — SQL DuckDB<br/>1. ketik ulang, join referensi<br/>2. 12 indikator via window function<br/>3. aturan kualitas"]
        Q{"Quality gate<br/>ditolak > 1% atau<br/>baris tidak lengkap: exit 3"}
        C["BERSIH / silver<br/>bersih/tahun=YYYY/part-0.parquet<br/>terurut grid_id, tanggal"]
        R["DITOLAK<br/>ditolak/tahun=YYYY/<br/>nilai + alasan"]
        D["AGREGAT / gold<br/>agregat/*.parquet<br/>bulanan x provinsi, bulanan x pulau,<br/>harian x pulau, bulanan x grid"]
        M["MODEL — src/model.py<br/>klasifikasi sifat hujan bulan depan<br/>latih 2016–2022, uji 2023–2025"]
    end

    subgraph HF["HuggingFace Datasets (penyimpanan)"]
        E[("bersih/ + agregat/")]
    end

    subgraph SCC["Streamlit Community Cloud — ± 1 GB RAM"]
        S["Deploy otomatis dari branch main<br/>app.py + src/queries.py<br/>DuckDB read_parquet hf://"]
    end

    K["GitHub Actions jaga_app_aktif.yml<br/>Playwright tiap 6 jam"]

    A1 --> B --> V --> T --> Q
    A2 --> T
    Q --> C
    Q --> R
    C --> D
    A3 --> D
    D --> M
    M --> E
    C --> E
    D --> E
    E -->|"read_parquet hf://"| S
    K -.->|"cegah tidur setelah ± 12 jam"| S
```

### 3.1 Sifat Pipeline

Sifat **idempoten**, **fail fast** (validasi skema), dan **reprodusibel** wajib ada sejak Phase 2. Sifat **inkremental**, **atomik**, dan **quality gate** dengan kode keluar adalah tambahan, dikerjakan jika waktu cukup (lihat Bagian 6.1).

| Sifat | Penerapan di `src/pipeline.py` |
|-------|--------------------------------|
| **Idempoten** | Setiap partisi `tahun=YYYY` ditimpa utuh (bukan `INSERT`). Dijalankan 1× atau 10×, hasilnya sama. |
| **Inkremental** | `manifest.json` menyimpan sha256 tiap file sumber. File tidak berubah → tahun dilewati. File tahun Y berubah → tahun Y **dan Y+1** diproses ulang, karena indikator bergulir awal tahun Y+1 bergantung pada data akhir tahun Y. |
| **Atomik** | Hasil ditulis ke `*.tmp` lalu `os.replace()`, sehingga tidak ada file setengah jadi. |
| **Fail fast** | Validasi skema (10 kolom wajib) → exit 2. Quality gate (ditolak > 1% atau jumlah baris ≠ 612 × jumlah hari) → exit 3, dan partisi tidak diterbitkan. |
| **Terobservasi** | Log per tahun ke stdout (`2019 | sumber 223380 | ditolak 14 | bersih 223380 | 0.41 s`). Kode keluar: 0 sukses, 1 error lain, 2 skema berubah, 3 kualitas gagal. |
| **Reprodusibel** | Versi paket dikunci di `requirements.txt`. Konfigurasi lewat environment variable (`PIPELINE_DATA_DIR`, `PIPELINE_MAKS_DITOLAK`). `HF_TOKEN` disimpan di `.env` (masuk `.gitignore`) atau di Secrets GitHub/HF. |

**Keputusan desain: karantina per nilai, bukan per baris.** Pada lab P11, baris yang melanggar aturan dipindahkan utuh ke `ditolak/`. Di dataset ini, satu nilai suhu yang salah tidak membuat curah hujan pada baris yang sama ikut salah. Jika barisnya dibuang, panel 612 titik × setiap hari menjadi bolong dan indikator bergulir rusak. Karena itu `ditolak/` menyimpan `(grid_id, tanggal, kolom, nilai_asli, alasan)`, sedangkan baris tetap ada di `bersih/` dengan nilai tersebut di-NULL-kan.

### 3.2 Skema Tabel

**Bersih: `bersih/tahun=YYYY/part-0.parquet`** (1 baris = 1 titik × 1 hari; total 2.235.636 baris; diurutkan `grid_id, tanggal` sehingga drill-down satu titik lewat `hf://` hanya membaca row group titik tersebut)

| Kolom | Tipe | Keterangan |
|-------|------|------------|
| `grid_id` | VARCHAR | ID titik grid |
| `tanggal` | DATE | Dari `TIMESTAMP_NS` asli |
| `tahun`, `bulan` | SMALLINT | Kolom partisi dan filter |
| `provinsi`, `pulau` | VARCHAR | Join tabel referensi (label pulau sudah dikoreksi) |
| `hujan_mm`, `et0_mm` | DOUBLE | Curah hujan dan evapotranspirasi acuan harian |
| `tmean`, `tmin`, `tmax` | DOUBLE | Suhu (°C); `tmax` NULL bila dikarantina |
| `rh_mean` | SMALLINT | Kelembapan relatif (%) |
| `hujan_7d`, `hujan_30d`, `hujan_90d` | DOUBLE | **Dihitung sendiri** dengan `SUM(...) OVER (... ROWS BETWEEN n PRECEDING AND CURRENT ROW)` |
| `hari_hujan_30d`, `hujan_maks_30d` | DOUBLE | Idem |
| `periode_kering_hari` | INTEGER | Hari kering (< 1 mm) berturut-turut: teknik *gaps-and-islands* dengan window function |
| `neraca_air_mm`, `neraca_air_30d` | DOUBLE | `hujan − ET0` harian dan akumulasi 30 hari |
| `flag_warmup` | BOOLEAN | Tanggal < 30 Mar 2016 |
| `_file_sumber`, `_dimuat_pada` | VARCHAR, TIMESTAMP | Jejak asal data |

**Agregat (dibaca `src/queries.py`)**

| Tabel | Grain | Perkiraan baris | Metrik |
|-------|-------|----------------:|--------|
| `bulanan_prov.parquet` | bulan × provinsi | 4.440 | hujan (rata-rata per titik), hari hujan, periode kering maks, neraca air, tmean, `baseline_mean`, `baseline_std`, `z_hujan`, `pct_normal`, `n_titik` |
| `bulanan_pulau.parquet` | bulan × pulau | 840 | idem, ditambah `oni` dan `dmi` |
| `harian_pulau.parquet` | tanggal × pulau | 25.571 | hujan rata-rata, % titik dalam periode kering ≥ 30 hari, neraca air 30 hari |
| `bulanan_grid.parquet` | bulan × titik grid | 73.440 | hujan bulanan, `z_hujan`, periode kering maks (untuk peta) |
| `hujan_ekstrem.parquet` | kejadian | 22.552 | titik-hari dengan hujan di atas persentil 99 titik tersebut |
| `ref_wilayah.parquet` | titik grid | 612 | `provinsi`, `pulau`, `elevasi_m`, `n_titik_prov`, `cakupan_rendah` |
| `prediksi_bulanan.parquet` | bulan × provinsi (periode uji) | 1.295 | kategori sebenarnya, kategori prediksi model, kategori baseline |
| `metrik_model.parquet` | model | 2 | macro-F1, akurasi, dan matriks kebingungan untuk model dan baseline |
| `indeks_iklim.parquet` | bulan | 120 | `oni`, `fase_enso` (El Niño ≥ +0,5; La Niña ≤ −0,5; Netral), `dmi`, `fase_iod` (IOD positif ≥ +0,4; IOD negatif ≤ −0,4; Netral) |

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- Bagaimana data dibaca? (Contoh: pembacaan langsung direktori file Parquet berpartisi temporal).
- Operasi analitik berat apa yang didelegasikan ke DuckDB? (Contoh: `SUMMARIZE`, window function running total, agregasi bulanan/wilayah).

### 4.2 Peran Polars (Transformasi Data)
- Operasi apa yang dilakukan di Polars? (Contoh: pembuatan fitur lag, moving average, dekomposisi temporal, atau pivoting).

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- Bagaimana mencegah aplikasi reload lambat saat pengguna mengubah filter? (Gunakan `@st.cache_data` pada fungsi kueri berat).
- Streamlit Community Cloud gratis hanya menyediakan memori sekitar 1 GB untuk satu aplikasi. Jangan memuat dataset mentah 1 juta baris ke memori Streamlit; simpan Parquet hasil olahan di HuggingFace Datasets dan biarkan DuckDB mengirim hasil ringkas saja.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik ringkasan (Total data, rata-rata, rekor ekstrem, tren persentase).
2. **Filter Interaktif (Sidebar):**
   - Pemilihan stasiun/wilayah, slider rentang tanggal, filter kategori.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** Line chart interaktif dengan range slider dan moving average.
   - **Tab 2 — Analisis Distribusi & Anomali:** Box plot dan deteksi pencilan.
   - **Tab 3 — Peta Wilayah / Spasial:** Choropleth map sebaran provinsi atau scatter map koordinat stasiun.
   - **Tab 4 — Tabel Data Detail:** Tampilan cuplikan data terfilter dengan opsi download ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Setiap anggota memegang satu peran, dan nilai perorangan dihitung dari rubrik peran tersebut (lihat bagian **Penilaian** di `README.md`).

| Anggota Tim | Peran | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------|-------------------------------------|
| Mahasiswa 1 | Data Backend | Pengunduhan dan pembersihan data, Parquet di HuggingFace Datasets, `src/queries.py`, test di `tests/` |
| Mahasiswa 2 | Aplikasi Frontend | `app.py`: filter, visualisasi Plotly, caching, narasi insight |
| Mahasiswa 3 | Repo & Deploy Maintainer | Branch protection dan review PR, GitHub Actions, Dockerfile, deploy ke Streamlit Community Cloud, README |
