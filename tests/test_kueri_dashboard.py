import pytest

from src import kueri_dashboard as k

SEMUA = ((), (), 1)


@pytest.fixture
def con(data_lokal):
    koneksi = k.buat_koneksi(data_lokal)
    yield koneksi
    koneksi.close()


def test_normal_adalah_rata_rata_semua_tahun(con):
    """Rata-rata pct_normal tertimbang di semua tahun harus tepat 100%."""
    kpi = k.query_kpi(con, SEMUA, tuple(range(1, 13)))
    assert kpi["tahun"].to_list() == [2016, 2017]
    assert kpi["hujan_mm"].mean() == pytest.approx((kpi["hujan_mm"] / kpi["pct_normal"] * 100).mean(), rel=1e-6)


def test_filter_pulau_dan_input_berbahaya(con):
    assert set(k.query_peta_grid(con, (("Jawa",), (), 1), 2017, (8, 9, 10))["pulau"]) == {"Jawa"}
    assert k.query_peta_grid(con, (("Jawa' OR '1'='1",), (), 1), 2017, (8,)).is_empty()


def test_dashboard_tetap_jalan_tanpa_hasil_model(con):
    assert k.query_metrik_model(con).is_empty()
    assert k.query_cakupan(con).height == 3


def test_kueri_selalu_di_utas_yang_sama():
    import threading

    from src.utas_data import jalankan

    nama = []
    for _ in range(3):
        utas = threading.Thread(target=lambda: nama.append(jalankan(threading.get_ident)))
        utas.start()
        utas.join()
    assert len(set(nama)) == 1
