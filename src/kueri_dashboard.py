"""Kueri khusus tampilan dashboard, dibangun di atas src/queries.py.

src/queries.py membaca tabel agregat dari Hugging Face. Dashboard membutuhkannya dalam bentuk lain
(per musim dan tahun, dirata-rata per titik), jadi tabel itu dimuat sekali ke DuckDB di memori,
lalu semua filter dijalankan di sana. Dengan begitu mengganti filter tidak perlu mengunduh ulang.
"""

import duckdb
import polars as pl

from src import queries

NAMA_PULAU = {"Java": "Jawa", "Sumatra": "Sumatera", "Bali and Nusa Tenggara": "Bali & Nusa Tenggara"}


def buat_koneksi(base_path: str | None = None) -> duckdb.DuckDBPyConnection:
    """Memuat tabel agregat ke memori. base_path dipakai untuk pengujian dengan data lokal."""
    lokasi = queries._resolve_base(base_path)
    sumber = queries.get_koneksi(use_httpfs=lokasi.startswith("hf://"))
    try:
        grid = queries.query_peta_grid(sumber, base_path=lokasi)
        iklim = queries.query_indeks_iklim(sumber, base_path=lokasi)
        try:
            prediksi, metrik = queries.query_prakiraan(sumber, base_path=lokasi)
        except duckdb.IOException:  # model belum dilatih: halaman lain tetap bisa dipakai
            prediksi, metrik = None, None
    finally:
        sumber.close()

    tanggal = pl.date(pl.col("tahun"), pl.col("bulan"), 1).alias("bulan")
    pulau = pl.col("pulau").replace(NAMA_PULAU)
    grid = grid.select(
        "grid_id", "provinsi", pulau, pl.col("latitude").alias("lat"), pl.col("longitude").alias("lon"), tanggal,
        "hujan_mm", pl.col("periode_kering_maks").alias("kering_maks"),
    )
    con = duckdb.connect()
    # Normal = rata-rata titik itu pada bulan yang sama di semua tahun, sama dengan definisi di src/agregat.py
    con.register("grid_sementara", grid.to_arrow())
    con.execute(
        "CREATE TABLE bulanan_grid AS SELECT *, AVG(hujan_mm) OVER (PARTITION BY grid_id, MONTH(bulan)) AS normal_mm FROM grid_sementara"
    )
    con.unregister("grid_sementara")
    tabel = {"indeks_iklim": iklim.select(tanggal, "oni", "dmi")}
    if prediksi is not None:
        tabel |= {"prediksi": prediksi.with_columns(pulau), "metrik": metrik}
    for nama, isi in tabel.items():
        con.register("sementara", isi.to_arrow())
        con.execute(f"CREATE TABLE {nama} AS SELECT * FROM sementara")
        con.unregister("sementara")
    con.execute(
        "CREATE TABLE cakupan AS SELECT provinsi, any_value(pulau) AS pulau, "
        "COUNT(DISTINCT grid_id) AS n_titik FROM bulanan_grid GROUP BY provinsi"
    )
    return con


def bangun_filter(pulau: tuple, provinsi: tuple, min_titik: int) -> tuple[str, list]:
    """Menyusun WHERE berparameter. Tuple kosong berarti semua wilayah."""
    syarat, nilai = ["provinsi IN (SELECT provinsi FROM cakupan WHERE n_titik >= ?)"], [min_titik]
    for kolom, pilihan in (("pulau", pulau), ("provinsi", provinsi)):
        if pilihan:
            syarat.append(f"{kolom} IN ({', '.join('?' * len(pilihan))})")
            nilai.extend(pilihan)
    return " AND ".join(syarat), nilai


def _jalankan(con, sql: str, nilai: list | None = None) -> pl.DataFrame:
    return con.cursor().sql(sql, params=nilai or []).pl()


def query_cakupan(con) -> pl.DataFrame:
    """Kolom: provinsi, pulau, n_titik."""
    return _jalankan(con, "SELECT provinsi, pulau, n_titik FROM cakupan ORDER BY pulau, provinsi")


def query_kpi(con, filter_wilayah: tuple, bulan: tuple) -> pl.DataFrame:
    """Satu baris per tahun. Kolom: tahun, hujan_mm, pct_normal, pct_titik_kering, oni, dmi."""
    where, nilai = bangun_filter(*filter_wilayah)
    daftar = ", ".join("?" * len(bulan))
    return _jalankan(con, f"""
        WITH titik AS (
            SELECT YEAR(bulan) AS tahun, grid_id, SUM(hujan_mm) AS hujan,
                   SUM(normal_mm) AS normal, MAX(kering_maks) AS kering
            FROM bulanan_grid WHERE {where} AND MONTH(bulan) IN ({daftar})
            GROUP BY ALL
        ), iklim AS (
            SELECT YEAR(bulan) AS tahun, AVG(oni) AS oni, AVG(dmi) AS dmi
            FROM indeks_iklim WHERE MONTH(bulan) IN ({daftar}) GROUP BY ALL
        )
        SELECT tahun, AVG(hujan) AS hujan_mm, 100 * SUM(hujan) / SUM(normal) AS pct_normal,
               100.0 * COUNT(*) FILTER (kering >= 30) / COUNT(*) AS pct_titik_kering,
               ANY_VALUE(oni) AS oni, ANY_VALUE(dmi) AS dmi
        FROM titik JOIN iklim USING (tahun) GROUP BY tahun ORDER BY tahun
    """, [*nilai, *bulan, *bulan])


def query_tren_bulanan(con, filter_wilayah: tuple) -> pl.DataFrame:
    """120 baris. Kolom: bulan, hujan_mm, normal_mm, pct_normal, oni, dmi."""
    where, nilai = bangun_filter(*filter_wilayah)
    return _jalankan(con, f"""
        SELECT bulan, AVG(hujan_mm) AS hujan_mm, AVG(normal_mm) AS normal_mm,
               100 * SUM(hujan_mm) / SUM(normal_mm) AS pct_normal,
               ANY_VALUE(oni) AS oni, ANY_VALUE(dmi) AS dmi
        FROM bulanan_grid JOIN indeks_iklim USING (bulan)
        WHERE {where} GROUP BY bulan ORDER BY bulan
    """, nilai)


def query_peta_grid(con, filter_wilayah: tuple, tahun: int, bulan: tuple) -> pl.DataFrame:
    """Satu baris per titik. Kolom: grid_id, provinsi, pulau, lat, lon, hujan_mm, pct_normal, kering_maks."""
    where, nilai = bangun_filter(*filter_wilayah)
    daftar = ", ".join("?" * len(bulan))
    return _jalankan(con, f"""
        SELECT grid_id, ANY_VALUE(provinsi) AS provinsi, ANY_VALUE(pulau) AS pulau,
               ANY_VALUE(lat) AS lat, ANY_VALUE(lon) AS lon, SUM(hujan_mm) AS hujan_mm,
               100 * SUM(hujan_mm) / NULLIF(SUM(normal_mm), 0) AS pct_normal,
               MAX(kering_maks) AS kering_maks
        FROM bulanan_grid
        WHERE {where} AND YEAR(bulan) = ? AND MONTH(bulan) IN ({daftar})
        GROUP BY grid_id ORDER BY grid_id
    """, [*nilai, tahun, *bulan])


def query_peta_animasi(con, filter_wilayah: tuple, tahun: int) -> pl.DataFrame:
    """Satu baris per titik per bulan. Kolom: bulan_ke, provinsi, lat, lon, pct_normal."""
    where, nilai = bangun_filter(*filter_wilayah)
    return _jalankan(con, f"""
        SELECT MONTH(bulan) AS bulan_ke, provinsi, lat, lon,
               100 * hujan_mm / NULLIF(normal_mm, 0) AS pct_normal
        FROM bulanan_grid WHERE {where} AND YEAR(bulan) = ?
    """, [*nilai, tahun])


def query_seri_grid(con, grid_id: str, bulan: tuple) -> pl.DataFrame:
    """Riwayat satu titik, 10 baris. Kolom: tahun, hujan_mm, normal_mm, pct_normal, kering_maks."""
    daftar = ", ".join("?" * len(bulan))
    return _jalankan(con, f"""
        SELECT YEAR(bulan) AS tahun, SUM(hujan_mm) AS hujan_mm, SUM(normal_mm) AS normal_mm,
               100 * SUM(hujan_mm) / NULLIF(SUM(normal_mm), 0) AS pct_normal,
               MAX(kering_maks) AS kering_maks
        FROM bulanan_grid WHERE grid_id = ? AND MONTH(bulan) IN ({daftar})
        GROUP BY tahun ORDER BY tahun
    """, [grid_id, *bulan])


def query_heatmap_anomali(con, filter_wilayah: tuple, tahun: int) -> pl.DataFrame:
    """Satu baris per provinsi per bulan. Kolom: provinsi, bulan_ke, pct_normal."""
    where, nilai = bangun_filter(*filter_wilayah)
    return _jalankan(con, f"""
        SELECT provinsi, MONTH(bulan) AS bulan_ke,
               100 * SUM(hujan_mm) / NULLIF(SUM(normal_mm), 0) AS pct_normal
        FROM bulanan_grid WHERE {where} AND YEAR(bulan) = ? GROUP BY ALL
    """, [*nilai, tahun])


def query_tabel_detail(con, filter_wilayah: tuple, tahun: int, bulan: tuple) -> pl.DataFrame:
    """Satu baris per provinsi. Kolom: provinsi, pulau, n_titik, hujan_mm, normal_mm, pct_normal, kering_maks."""
    where, nilai = bangun_filter(*filter_wilayah)
    daftar = ", ".join("?" * len(bulan))
    return _jalankan(con, f"""
        SELECT provinsi, ANY_VALUE(pulau) AS pulau, COUNT(DISTINCT grid_id) AS n_titik,
               SUM(hujan_mm) / COUNT(DISTINCT grid_id) AS hujan_mm,
               SUM(normal_mm) / COUNT(DISTINCT grid_id) AS normal_mm,
               100 * SUM(hujan_mm) / SUM(normal_mm) AS pct_normal, MAX(kering_maks) AS kering_maks
        FROM bulanan_grid
        WHERE {where} AND YEAR(bulan) = ? AND MONTH(bulan) IN ({daftar})
        GROUP BY provinsi ORDER BY pct_normal
    """, [*nilai, tahun, *bulan])


def query_metrik_model(con) -> pl.DataFrame:
    """Kolom: model, macro_f1, akurasi, cm_json, n_latih, n_uji. Kosong bila model belum dilatih."""
    if not _jalankan(con, "SELECT 1 FROM information_schema.tables WHERE table_name = 'metrik'").height:
        return pl.DataFrame()
    return _jalankan(con, "SELECT * FROM metrik")


def query_uji_model(con, filter_wilayah: tuple, tahun: int) -> pl.DataFrame:
    """Tebakan model per provinsi per bulan. Kolom: provinsi, bulan_ke, aktual, model, dasar."""
    where, nilai = bangun_filter(*filter_wilayah)
    return _jalankan(con, f"""
        SELECT provinsi, target_bulan AS bulan_ke, kategori_aktual AS aktual,
               prediksi_model AS model, prediksi_baseline AS dasar
        FROM prediksi WHERE {where} AND target_tahun = ? ORDER BY provinsi, bulan_ke
    """, [*nilai, tahun])
