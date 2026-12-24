"""Pengganti sementara src/queries.py selama backend belum siap.

Angkanya nyata: agregat bulanan dari dataset agroklimat, disimpan di data/contoh/.
Setiap fungsi di sini menunjukkan nama, parameter, dan kolom hasil yang dibutuhkan
app.py. Setelah src/queries.py siap, ganti baris import di app.py lalu hapus file ini.
"""

from pathlib import Path

import duckdb
import polars as pl

FOLDER = Path(__file__).parent / "data" / "contoh"


def buat_koneksi() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for tabel in ("bulanan_grid", "indeks_iklim"):
        lokasi = (FOLDER / f"{tabel}.parquet").as_posix()
        con.execute(f"CREATE TABLE {tabel} AS SELECT * FROM read_parquet('{lokasi}')")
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
