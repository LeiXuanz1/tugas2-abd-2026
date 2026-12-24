"""Satu utas tetap untuk DuckDB, Polars, dan PyArrow.

Streamlit membuat utas baru setiap kali filter diganti, lalu membuangnya. Pustaka yang ditulis dengan C++ atau Rust
bisa membuat server mati tanpa pesan bila pertama kali dimuat di utas yang kemudian dibuang. Karena itu ketiganya
dimuat di utas yang hidup selama server hidup, dan semua kueri juga dijalankan di sana, satu per satu.

Modul ini harus diimpor paling awal di app.py, sebelum duckdb dan polars.
"""

import importlib
from concurrent.futures import ThreadPoolExecutor


def _muat_pustaka() -> None:
    for nama in ("numpy", "pyarrow", "pandas", "polars", "duckdb"):
        importlib.import_module(nama)


_utas = ThreadPoolExecutor(max_workers=1, thread_name_prefix="data", initializer=_muat_pustaka)


def jalankan(fungsi, *argumen):
    """Menjalankan fungsi di utas tetap dan menunggu hasilnya."""
    return _utas.submit(fungsi, *argumen).result()


jalankan(int)  # memulai utas sekarang, supaya pustaka sudah dimuat sebelum modul lain mengimpornya
