# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Segitiga Kotak  
**Topik / Judul Produk Data:** **PantauKemarau**: Dashboard Anomali Hujan dan Kekeringan Agroklimat Indonesia 2016–2025

> **Catatan revisi (24 Desember 2026).** Dokumen ini awalnya rencana Phase 1. Bagian 4.1–4.4, 5, dan 6 sudah disesuaikan dengan produk yang jadi. Perbedaan utama dari rencana:
>
> | Rencana awal | Yang dibuat | Alasan |
> |---|---|---|
> | 5 tab (`st.tabs`) | 6 halaman (`st.navigation`) | Tiap pertanyaan punya alamat sendiri dan bisa dibagikan; hanya grafik di halaman yang dibuka yang dihitung |
> | Filter rentang bulan dalam `st.form` | Tombol tahun + pilihan musim, langsung berlaku | Perbandingan antarmusim lebih jelas; kueri cukup cepat karena tabel agregat sudah ada di memori |
> | Peta `px.scatter_map` | Peta petak 0,5° mengikuti garis pantai | Satu petak = satu titik data, dan tidak bergantung pada server peta luar |
> | Pilihan variabel, neraca air, pita ±1σ, seri harian per titik, tabel hujan ekstrem | Tidak ditampilkan | Dipangkas supaya dashboard fokus pada satu pertanyaan. Tabelnya tetap dibuat pipeline dan tersedia di Hugging Face |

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
3. **Kekeringan berkepanjangan.** Selain total hujan, dashboard menampilkan panjang periode kering berturut-turut, yang lebih relevan bagi tanaman. Neraca air 30 hari (hujan dikurangi penguapan) dihitung di pipeline dan tersedia di dataset, tetapi belum ditampilkan.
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
| Dipole Mode Index (DMI) bulanan | NOAA Climate Prediction Center (ERSSTv6) | 120 baris | Indeks IOD: selisih anomali suhu laut Samudra Hindia barat dan timur; ambang IOD positif/negatif ±0,4 °C |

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

Pendekatan **ELT berlapis**: data mentah dimuat apa adanya, lalu ditransformasi dengan SQL di DuckDB. Hasilnya adalah lapisan **raw → bersih (+ ditolak) → agregat**. Parquet hasil olahan dipublikasikan di **HuggingFace Datasets**, dan dashboard di-deploy ke **Streamlit Community Cloud** (memori ± 1 GB, tanpa Docker) yang membaca data langsung lewat `hf://`. Dashboard **hanya membaca lapisan agregat**. Setiap tahun diproses sebagai **satu partisi utuh**.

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
        S["Deploy otomatis dari branch main<br/>app.py → kueri_dashboard.py → queries.py<br/>DuckDB read_parquet hf://"]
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

**Bersih: `bersih/tahun=YYYY/part-0.parquet`** (1 baris = 1 titik × 1 hari; total 2.235.636 baris; diurutkan `grid_id, tanggal` sehingga membaca satu titik lewat `hf://` hanya menyentuh row group titik tersebut)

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
| `prediksi_bulanan.parquet` | bulan × provinsi (periode uji) | 1.332 | kategori sebenarnya, kategori prediksi model, kategori baseline |
| `metrik_model.parquet` | model | 2 | macro-F1, akurasi, dan matriks kebingungan untuk model dan baseline |
| `indeks_iklim.parquet` | bulan | 120 | `oni`, `fase_enso` (El Niño ≥ +0,5; La Niña ≤ −0,5; Netral), `dmi`, `fase_iod` (IOD positif ≥ +0,4; IOD negatif ≤ −0,4; Netral) |

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)

**Di pipeline (`src/pipeline.py`, tahap Transform):**
- **Ketik ulang dan join referensi:** `TIMESTAMP_NS` → `DATE`, nama kolom baku, `LEFT JOIN ref_wilayah` untuk provinsi dan pulau.
- **12 indikator dihitung sendiri** dengan window function. Untuk memproses tahun Y, transform membaca partisi raw Y−1 utuh sebagai konteks, lalu hanya menulis baris tahun Y. Ini membuat indikator 90 hari dan periode kering (maks 188 hari di data ini) benar di awal tahun.
- **Aturan kualitas** dengan `CASE WHEN ... THEN 'alasan'` → `ditolak/`; `try_cast` untuk konversi tipe.
- **Agregat:** `GROUP BY date_trunc('month', tanggal), provinsi`. Baseline per bulan kalender: `AVG(hujan) OVER (PARTITION BY provinsi, bulan)` dan `STDDEV_SAMP(...)`. Ambang ekstrem per titik: `QUANTILE_CONT(hujan_mm, 0.99) OVER (PARTITION BY grid_id)`. Hasil ditulis dengan `COPY ... TO ... (FORMAT parquet)`.

**Di dashboard (`src/queries.py`, tanpa `import streamlit`, sehingga bisa diuji di notebook):**
- Sumber data: `read_parquet('hf://datasets/theworldisugly/agroklimat-indonesia/agregat/...')`. Repo dataset bersifat publik, sehingga tidak perlu token.
- `bangun_filter(pulau, provinsi, bulan_awal, bulan_akhir, musim)` → `(where, params)` dengan placeholder `?`. Nilai dari widget tidak pernah disisipkan dengan f-string. Nama variabel yang dipilih pengguna (hujan / neraca air / suhu) divalidasi dengan **whitelist**.
- `query_peta_grid`, `query_indeks_iklim`, `query_prakiraan`, dan `query_tren_bulanan` dipakai dashboard. `hitung_korelasi_lag` menghitung korelasi ONI/DMI dengan jeda 0–6 bulan.

**Di `src/kueri_dashboard.py` (di atas `queries.py`):**
- Tabel `bulanan_grid` (73.440 baris) dan `indeks_iklim` dimuat **sekali** ke DuckDB di memori saat server mulai. Setelah itu semua filter dijalankan di sana, tanpa mengunduh ulang.
- Kueri per musim dan tahun, dirata-rata per titik grid: `query_kpi`, `query_tren_bulanan`, `query_peta_grid`, `query_peta_animasi`, `query_seri_grid`, `query_heatmap_anomali`, `query_tabel_detail`, `query_uji_model`. Semuanya memakai placeholder `?` dan `con.cursor()`.
- Hanya kolom yang dibutuhkan yang dipilih. Hasil per kueri 10–7.344 baris (**data seukuran grafik**).

### 4.2 Peran Polars (Transformasi Data)

- **Di pipeline (Extract-Load):** `pl.scan_parquet` (lazy) membaca file sumber, menambahkan `_file_sumber` dan `_dimuat_pada`, lalu `sink_parquet` ke `raw/tahun=YYYY/`. Polars juga membangun tabel referensi wilayah dari `grid_points_enriched.csv` (koreksi label pulau, hitung `n_titik` per provinsi) dan menormalkan file ONI dan DMI menjadi satu tabel `indeks_iklim`.
- **Di dashboard** (pada hasil kueri yang kecil):
  - `shift(k)` untuk **korelasi dengan jeda** ONI dan DMI → anomali hujan (k = 0–6 bulan), untuk melihat indeks mana yang lebih erat hubungannya dengan hujan di tiap pulau.
  - Penyaringan tahun terpilih, median periode kering per pulau, dan pengurutan untuk grafik.

Pembagian kerja: **DuckDB memindai dan mengagregasi, Polars merapikan dan menurunkan metrik dari hasil yang sudah kecil.** Tidak ada `pl.read_parquet()` seluruh file di `app.py`.

### 4.3 Strategi Optimasi Memori & Caching Streamlit

| Lapisan | Teknik |
|---------|--------|
| Data | Dashboard membaca Parquet agregat (± 2,7 MB) dari HF Datasets lewat `hf://`. Data besar tidak disimpan di repo. |
| Koneksi | `@st.cache_resource def koneksi()`: satu koneksi DuckDB per server, dipakai semua sesi. Koneksi yang membaca `hf://` dibatasi `SET memory_limit = '400MB'`. |
| Hasil kueri | `@st.cache_data(ttl="1h", max_entries=200) def ambil(nama_fungsi, *argumen)`. Argumen berupa tuple agar dapat di-hash; kunci cache = nama kueri + kombinasi filter. |
| Kontrol rerun | Klik petak di peta dibungkus `@st.fragment`, jadi hanya kartu peta yang dihitung ulang, bukan seluruh halaman. |
| State | `st.session_state` hanya untuk pilihan pengguna (titik terpilih, tahun), bukan DataFrame. |
| Stabilitas | DuckDB, Polars, dan PyArrow dimuat dan dijalankan di **satu utas tetap** (`src/utas_data.py`). Dibuat setelah server sempat mati di Windows ketika tahun diganti berkali-kali dengan cepat. |
| Grafik | Maksimal 612 titik per peta dan 7.344 petak untuk animasi 12 bulan. |
| Pengukuran | Memori proses ± 320 MB setelah 60 pergantian tahun beruntun (diukur di Linux, 24 Des 2026), di bawah batas ± 1 GB Streamlit Community Cloud. |

### 4.4 Analitik Lanjutan: Prakiraan Sifat Hujan Bulan Depan

Tujuannya memberi **peringatan dini**: apakah hujan bulan depan di suatu provinsi akan Bawah Normal, Normal, atau Atas Normal (ambang < 85% / 85–115% / > 115% dari rata-rata bulan yang sama).

| Komponen | Rancangan |
|----------|-----------|
| Data latih | `bulanan_prov` (4.440 baris) + `indeks_iklim`. Model dilatih dari tabel agregat, bukan dari 2,2 juta baris harian, sehingga hemat memori. |
| Fitur | Persen dari normal bulan ini dan 1–2 bulan sebelumnya (`shift`), ONI dan DMI bulan ini dan 1–3 bulan sebelumnya, bulan kalender, pulau |
| Target | Kategori sifat hujan **bulan berikutnya** |
| Pembagian data | Berbasis waktu, tanpa acak: latih 2016–2022, uji 2023–2025. Dengan begitu, data masa depan tidak bocor ke data latih. |
| Model | `HistGradientBoostingClassifier` (scikit-learn), disimpan dengan `joblib` |
| Baseline | *Persistence*: kategori bulan depan dianggap sama dengan bulan ini |
| Metrik | Macro-F1 dan akurasi pada periode uji, dibandingkan dengan baseline; matriks kebingungan per kategori |
| Keluaran | `prediksi_bulanan.parquet` dan `metrik_model.parquet`, dibaca dashboard di halaman Prakiraan |

Model dianggap berguna hanya jika macro-F1-nya lebih tinggi daripada baseline. Hasil apa pun, termasuk jika model kalah dari baseline, dilaporkan apa adanya di dashboard.

**Hasil (uji 2023–2025, 1.332 bulan-provinsi):**

| | Macro-F1 | Akurasi | Bulan "Bawah Normal" yang dikenali |
|---|---:|---:|---:|
| `HistGradientBoostingClassifier` | 0,395 | 0,437 | 30% |
| Baseline *persistence* | **0,479** | **0,480** | **51%** |

Model **belum mengalahkan baseline**. Matriks kebingungan menunjukkan penyebabnya: model menebak "Normal" pada 65% kasus, padahal yang benar-benar normal 37%. Halaman Prakiraan menampilkan hasil ini beserta peringatan untuk memakai prakiraan BMKG.

---

## 5. Tampilan Dashboard

```text
┌────────────────────┬────────────────────────────────────────────────────────────────┐
│ MENU               │ PantauKemarau / Ringkasan              Data Jan 2016 – Des 2025│
│ ▸ Ringkasan        │ Ringkasan                    [pita 120 bulan: jingga ↔ biru]   │
│   Peta             │ (Indonesia)(Agu–Okt 2019)    [2016][2017] … [2019] … [2025]    │
│   Tren dan iklim   │────────────────────────────────────────────────────────────────│
│   Provinsi         │ 35% lebih kering                    [peta petak Indonesia]     │
│   Prakiraan        │ ┌───────────┬───────────┬───────────┬───────────┐              │
│   Data             │ │Hujan      │Titik      │ONI        │DMI        │ st.metric    │
│ FILTER             │ │467 mm     │kering≥30h │+0,3       │+0,98      │ + delta      │
│ Musim [Agu–Okt ▾]  │ └───────────┴───────────┴───────────┴───────────┘              │
│ Pulau [Semua ▾]    │ [hujan per bulan]              [peringkat 10 tahun]            │
│ Provinsi [Semua ▾] │ [seri 10 tahun]                [KARTU INSIGHT]                 │
│ ○ sembunyikan <5   │ [tabel provinsi terkering]                                     │
│ ● latar bergerak   │ kaki: sumber data, cara membaca warna, catatan BMKG            │
└────────────────────┴────────────────────────────────────────────────────────────────┘
```

1. **KPI** (`st.metric` dengan delta terhadap tahun sebelumnya): hujan per titik, persentase titik yang pernah kering ≥ 30 hari berturut-turut, ONI, dan DMI beserta fasenya. Tiap kartu memuat grafik mini 10 tahun.
2. **Filter:** tahun, musim, pulau, provinsi, dan tombol untuk menyembunyikan provinsi dengan < 5 titik. Kombinasi yang tidak menghasilkan data menampilkan pesan, bukan error.
3. **Enam halaman, satu halaman satu pertanyaan** (18 grafik Plotly: batang, garis, heatmap, box plot, dan peta petak):

| Halaman | Pertanyaan | Grafik |
|---------|-----------|--------|
| Ringkasan | Apakah musim ini lebih kering dari biasanya? | Hujan per bulan vs rata-rata, peringkat 10 tahun, seri 120 bulan |
| Peta | Di titik mana kekeringan terkonsentrasi? | Peta petak yang bisa diklik dan diputar per bulan, riwayat satu titik, sebaran 612 titik |
| Tren dan iklim | Bulan mana yang menyimpang, dan apa hubungannya dengan ENSO dan IOD? | Tahun terpilih vs tahun lain, selisih bulanan, ONI dan DMI, korelasi dengan jeda 0–6 bulan |
| Provinsi | Kapan dan di mana anomali terjadi? | Heatmap provinsi × bulan, peringkat provinsi, box plot periode kering |
| Prakiraan | Seberapa tepat model menebak bulan berikutnya? | Skor model vs baseline, matriks kebingungan, tebakan per provinsi |
| Data | Berapa angka persisnya? | Tabel per provinsi, unduhan CSV, sumber, dan definisi |

4. **Lima narasi insight**, satu di tiap halaman kecuali Data, pada kartu gelap bertanda "Insight". Isinya selalu berurutan: temuan, angka, artinya bagi pengguna, lalu batasannya. Angkanya dihitung dari data lengkap dan tidak mengikuti filter.
5. **Latar mengikuti data:** lanskap di belakang halaman berubah dari gurun sampai badai menurut hujan musim terpilih (persen dari rata-rata, batas 70, 85, 115, dan 120). Batas 85 dan 115 mengikuti kategori sifat hujan BMKG; 70 dan 120 ditentukan tim untuk menandai sekitar sepersepuluh musim paling ekstrem per pulau. Latar hanya ilustrasi dan bisa dibuat diam.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

| Anggota | Akun GitHub | Peran | Wilayah file |
|---------|-------------|-------|--------------|
| Mahasiswa 1 | @LeiXuanz1 (pemilik fork) | **Aplikasi Frontend + Repo & Deploy Maintainer** | `app.py`, `.streamlit/config.toml`; `.github/`, `Dockerfile`, `requirements.txt`, `packages.txt`, `README.md`, `.gitignore` |
| Mahasiswa 2 | @Xwafcode | **Data Backend** | `src/`, `tests/`, `scripts/`, `notebooks/`, `data/README.md`, `data/external/`, dataset di HuggingFace Datasets |

`docs/architecture.md` tidak termasuk wilayah peran mana pun, sehingga dikerjakan bersama.

### 6.1 Tanggung Jawab per Peran

**Mahasiswa 2: Data Backend**

| Pekerjaan | File |
|-----------|------|
| Pipeline: unduh dari HF Datasets, extract-load, transform 12 indikator (window function), validasi skema, karantina nilai salah | `src/pipeline.py` |
| Agregat: baseline, skor-z, `pct_normal`, indeks iklim, tabel peta | `src/agregat.py` |
| Analitik lanjutan: model prakiraan, latih/uji berbasis waktu, metrik vs baseline (Bagian 4.4) | `src/model.py` |
| Query engine untuk dashboard: kueri berparameter (`?`), whitelist variabel, baca `hf://` | `src/queries.py` |
| Test | `tests/test_pipeline.py`, `tests/test_agregat.py`, `tests/test_queries.py`, `tests/test_model.py` |
| Panduan dataset dan indeks iklim | `data/README.md`, `data/external/indeks_iklim.csv` |
| Publikasi Parquet ke HuggingFace Datasets | — |

**Mahasiswa 1: Aplikasi Frontend**

| Pekerjaan | File |
|-----------|------|
| Kerangka 6 halaman, filter, 4 KPI `st.metric` | `app.py` |
| 18 grafik Plotly (Bagian 5), penanganan hasil kosong | `app.py` |
| Minimal 5 narasi insight, termasuk satu tentang hasil model | `app.py` |
| Caching (`@st.cache_resource` untuk koneksi, `@st.cache_data` untuk hasil kueri), `@st.fragment` untuk drill-down | `app.py` |
| Tema, gaya, dan gambar latar | `.streamlit/config.toml`, `aset/` |
| Kueri per musim untuk tampilan dan utas tetap untuk data (membantu Data Backend) | `src/kueri_dashboard.py`, `src/utas_data.py` |

**Mahasiswa 1: Repo & Deploy Maintainer**

| Pekerjaan | File / tempat |
|-----------|---------------|
| Branch protection di `main`: wajib PR, 1 approval, dan status check CI | Settings → Branches |
| CI: compile, ruff, pytest | `.github/workflows/lint_check.yml` |
| Jaga dashboard tetap aktif; isi variabel `STREAMLIT_URL` | `.github/workflows/jaga_app_aktif.yml` |
| Versi paket dikunci | `requirements.txt` (+ `packages.txt` jika perlu) |
| Docker untuk menjalankan secara lokal | `Dockerfile` |
| Deploy ke Streamlit Community Cloud dari `main` | Streamlit Community Cloud |
| README: tautan, Insight Utama (≥ 5), Etika Data dan UU PDP, AI Disclosure; rilis `v1.0` | `README.md`, GitHub Releases |
| Aturan file yang diabaikan | `.gitignore` |

Fitur pipeline lanjutan (manifest inkremental, penulisan atomik, kode keluar, quality gate) bersifat **tambahan**.

### 6.2 Aturan Kolaborasi

- **Tidak ada push langsung ke `main`.** Setiap perubahan masuk lewat Pull Request yang lolos CI dan di-review anggota lain (branch protection).
- **Proyek di-review anggota lain**. Satu fitur = satu branch = satu PR; jangan menggabungkan banyak fitur ke satu PR.
- **Antarmuka antar peran:** `app.py` mengambil data lewat `src/kueri_dashboard.py` dan `src/queries.py`, tidak pernah membaca file data sendiri. Selama pipeline belum selesai, Frontend memakai data contoh dengan nama kolom yang sama.
- Membantu peran lain boleh, tetapi tidak dihitung untuk nilai peran sendiri.


### 6.3 Test yang Direncanakan (Data Backend)

| File | Test wajib | Test tambahan |
|------|------------------|---------------|
| `test_pipeline.py` | (1) Kontrak data bersih: `(grid_id, tanggal)` unik, 612 titik per hari, tidak ada `tmax − tmean > 12`. (2) Indikator hasil pipeline = indikator resmi dataset untuk tahun 2017. (3) Skema sumber berubah → error yang jelas. | idempoten; inkremental; quality gate |
| `test_agregat.py` | (4) Total hujan di agregat = total di data bersih. (5) `indeks_iklim` lengkap dan wajar: 120 bulan, nilai −3..+3, cocok dengan peristiwa yang diketahui. | grain `bulanan_prov` 120 × 37 |
| `test_queries.py` | (6) Filter berparameter hanya mengembalikan wilayah terpilih. (7) Masukan `"Jawa' OR '1'='1"` mengembalikan 0 baris tanpa error. | whitelist variabel |
| `test_kueri_dashboard.py` | (9) Rata-rata di semua tahun tepat 100%. (10) Filter pulau dan masukan berbahaya. (11) Dashboard tetap jalan tanpa hasil model. (12) Kueri selalu di utas yang sama. | — |
| `test_model.py` | (8) Tidak ada data uji (2023–2025) di data latih, dan metrik tercatat untuk model dan baseline. | — |

Test memakai tabel kecil buatan sendiri, sehingga bisa berjalan di GitHub Actions tanpa mengunduh dataset (pola yang sama dengan contoh test dari dosen). Test (2) dijalankan secara lokal dan otomatis dilewati jika file pembanding tidak ada.

---
