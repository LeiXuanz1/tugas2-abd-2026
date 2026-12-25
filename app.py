"""PantauKemarau: dashboard anomali hujan dan kekeringan Indonesia 2016-2025.

Tata letak diadaptasi dari TailAdmin (MIT), lihat aset/LISENSI-TailAdmin.txt.
"""

import json
import re
from base64 import b64encode
from html import escape
from pathlib import Path
from urllib.parse import quote

from src.utas_data import jalankan  # harus sebelum duckdb dan polars, lihat penjelasan di berkasnya

# isort: split
import duckdb
import plotly.graph_objects as go
import polars as pl
import streamlit as st
from plotly.colors import sample_colorscale

from src import kueri_dashboard as kueri
from src import queries

# --- Konstanta ------------------------------------------------------------------
ASET = Path(__file__).parent / "aset"
ABU_100, ABU_200, ABU_300, ABU_500, ABU_800 = "#F2F4F7", "#E4E7EC", "#D0D5DD", "#5D6B82", "#1D2939"
LAUT = "#F9FAFB"  # sama dengan latar bingkai peta
KERING, BASAH = "#E8590C", "#1570EF"
SKALA = [[0, "#D9480F"], [0.25, "#F6A36B"], [0.5, "#E9ECF0"], [0.75, "#84B4F6"], [1, "#175CD3"]]
# Suasana latar: (batas atas persen dari rata-rata, nama, skala warna peta, legenda).
# 85 dan 115 adalah batas sifat hujan BMKG. Di bawah 70 dan mulai 120 kira-kira sepersepuluh musim paling ekstrem per pulau.
SKALA_KERING, SKALA_BASAH = [[0, "#FFF6EC"], [0.5, "#EFA268"], [1, "#6B2204"]], [[0, "#1B2E52"], [0.5, "#76AAEC"], [1, "#F0F7FF"]]
SUASANA = [
    (70, "gurun", SKALA_KERING, "Makin terang, makin kering"),
    (85, "kering", SKALA_KERING, "Makin terang, makin kering"),
    (115, "normal", [[0, "#FF9A4D"], [0.5, "#EDF3F8"], [1, "#0A2A55"]], "Jingga lebih kering, biru tua lebih basah"),
    (120, "hujan", SKALA_BASAH, "Makin terang, makin basah"),
    (float("inf"), "badai", SKALA_BASAH, "Makin terang, makin basah"),
]
WARNA_ONI, WARNA_DMI = "#B54708", "#6941C6"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
MUSIM = {
    "Agustus–Oktober": (8, 9, 10),
    "Setahun penuh": tuple(range(1, 13)),
    "Januari–Maret": (1, 2, 3),
    "April–Juni": (4, 5, 6),
    "Juli–September": (7, 8, 9),
    "Oktober–Desember": (10, 11, 12),
}
IKON = {  # garis 24 x 24
    "hujan": '<path d="M7 15a4.500 4.500 0 1 1 .8-8.900A5.500 5.500 0 0 1 18.300 8 3.600 3.600 0 0 1 17.500 15M8.500 18l-1 2.500M12.500 17l-1.500 4M16.500 18l-1 2.500"/>',
    "kering": '<circle cx="12" cy="9" r="3.500"/><path d="M12 2.500v1.200M5.500 9H4.300M19.700 9h-1.200M7.400 4.400l.8.8M16.600 4.400l-.8.8M3 17h5.500l2-2 2.500 4 2-2h6M8.500 17l-1 4M15 17l1.500 4"/>',
    "pasifik": '<path d="M2.500 8c2.400-2 4.700-2 7 0s4.700 2 7 0 3.500-1.500 5-.8M2.500 13c2.400-2 4.700-2 7 0s4.700 2 7 0 3.500-1.500 5-.8M2.500 18c2.400-2 4.700-2 7 0s4.700 2 7 0 3.500-1.500 5-.8"/>',
    "hindia": '<path d="M10 13.500V5a2 2 0 1 1 4 0v8.500a4 4 0 1 1-4 0zM12 9v7M17.500 6H20M17.500 9.500H20"/>',
}

st.set_page_config(page_title="PantauKemarau", page_icon=str(ASET / "ikon.svg"), layout="wide")
st.html(f"<style>{(ASET / 'gaya.css').read_text(encoding='utf-8')}</style>")
st.logo(str(ASET / "logo.svg"), size="large", icon_image=str(ASET / "ikon.svg"))


# --- Data: koneksi dan kueri di-cache ----------------------------------------------
@st.cache_resource(show_spinner="Mengambil data dari Hugging Face...")
def koneksi():
    return jalankan(kueri.buat_koneksi)


@st.cache_data(ttl="1h", max_entries=200, show_spinner=False)
def ambil(nama_fungsi: str, *argumen) -> pl.DataFrame:
    """Menjalankan satu fungsi kueri. Kombinasi filter yang sama dibaca dari cache."""
    return jalankan(getattr(kueri, nama_fungsi), koneksi(), *argumen)


@st.cache_data(show_spinner=False)
def daratan() -> dict[str, list]:
    """Garis pantai Natural Earth 1:10m (domain publik), sudah disederhanakan."""
    return json.loads((ASET / "daratan.json").read_text())


@st.cache_data(show_spinner=False)
def garis_pantai() -> dict[str, str]:
    """Garis pantai sebagai path untuk peta Plotly."""
    return {k: " ".join("M" + " L".join(f"{x},{y}" for x, y in p) + " Z" for p in v) for k, v in daratan().items()}


# --- Fungsi bantu tampilan ------------------------------------------------------------
def angka(nilai: float, desimal: int = 0) -> str:
    """Format Indonesia: 1.234,5."""
    return f"{nilai:,.{desimal}f}".translate(str.maketrans(",.", ".,"))


def tanda(nilai: float, desimal: int = 0) -> str:
    return ("+" if nilai >= 0 else "−") + angka(abs(nilai), desimal)


def tanda_ascii(nilai: float, desimal: int = 0) -> str:
    """st.metric hanya mengenali tanda minus biasa untuk menentukan arah panah."""
    return tanda(nilai, desimal).replace("−", "-")


def nama_fase(oni: float, dmi: float) -> tuple[str, str]:
    enso = "El Niño" if oni >= 0.5 else "La Niña" if oni <= -0.5 else "Netral"
    iod = "IOD positif" if dmi >= 0.4 else "IOD negatif" if dmi <= -0.4 else "Netral"
    return enso, iod


def sifat_hujan(persen: float) -> tuple[str, str]:
    """Kategori yang lazim dipakai BMKG, dan kelas warna lencananya."""
    if persen < 85:
        return "Bawah normal", "kering"
    return ("Atas normal", "basah") if persen > 115 else ("Normal", "")


def singkat(provinsi: str) -> str:
    return provinsi.replace("Daerah Istimewa", "DI")


def lencana(teks: str, kelas: str = "") -> str:
    return f'<span class="lencana {kelas}">{escape(teks)}</span>'


def kepala(judul: str, keterangan: str = "") -> None:
    st.html(f'<div class="kepala-kartu"><h3>{escape(judul)}</h3>' + (f"<p>{escape(keterangan)}</p>" if keterangan else "") + "</div>")


def gambar_svg(isi: str, viewbox: str, alt: str = "") -> str:
    """st.html membuang tag <svg>, jadi gambar disisipkan sebagai <img> data URI."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}">{isi}</svg>'
    return f'<img src="data:image/svg+xml,{quote(svg)}" alt="{escape(alt)}">'


def grafik_mini(kolom: str, desimal: int) -> str:
    """Sepuluh batang, satu per tahun; tahun terpilih berwarna. Nilai negatif digambar ke bawah garis nol."""
    nilai = kpi[kolom].to_list()
    atas, bawah = max(*nilai, 0), min(*nilai, 0)
    rentang = (atas - bawah) or 1
    # Warna batang terpilih mengikuti lencana: netral atau normal tetap abu tua
    enso, iod = nama_fase(kini["oni"], kini["dmi"])
    fase = {"El Niño": "kering", "IOD positif": "kering", "La Niña": "basah", "IOD negatif": "basah"}
    arah = fase.get({"oni": enso, "dmi": iod}[kolom]) if kolom in ("oni", "dmi") else sifat_hujan(kini["pct_normal"])[1]
    batang = "".join(
        f'<i class="{arah or "netral" if t == tahun else ""}" title="{t}: {angka(v, desimal)}" '
        f'style="top:{(atas - max(v, 0)) / rentang * 100:.1f}%;height:{max(abs(v) / rentang * 100, 3):.1f}%;'
        f'left:{n * 10 + 1.5}%;transform-origin:{"bottom" if v >= 0 else "top"};animation-delay:{0.25 + n * 0.05:.2f}s"></i>'
        for n, (t, v) in enumerate(zip(kpi["tahun"], nilai)))
    return f'<div class="mini" role="img" aria-label="Perbandingan 2016–2025">{batang}</div><div class="mini-ket"><span>2016</span><span>2025</span></div>'


def kartu_metrik(kunci: str, nama: str, nilai: str, delta: str, mini: str, warna: str = "off", bantuan: str | None = None) -> None:
    """Kartu KPI: ikon di atas, st.metric di bawah. warna: normal (naik = biru), inverse (naik = jingga), off (abu)."""
    garis = (f'<g fill="none" stroke="{ABU_800}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{IKON[kunci]}</g>')
    with st.container(key=f"kartu_kpi_{kunci}", height="stretch"):
        st.html(f'<div class="ikon">{gambar_svg(garis, "0 0 24 24")}</div>')
        st.metric(nama, nilai, delta, delta_color=warna, delta_arrow="off" if warna in ("off", "red", "blue") else "auto", help=bantuan)
        st.html(mini)


def rapikan(fig: go.Figure, tinggi: int, judul_x: str | None = None, judul_y: str | None = None, **layout) -> go.Figure:
    """Gaya yang sama untuk semua grafik, termasuk label sumbunya."""
    fig.update_layout(
        height=tinggi, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.",
        font=dict(family="Outfit, sans-serif", size=13, color=ABU_500),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=ABU_200, font=dict(color=ABU_800, size=13, family="Outfit")),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, xanchor="left"), barcornerradius=5,
    )
    fig.update_layout(**{"margin": dict(l=0, r=0, t=10, b=0), **layout})
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=ABU_200, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=ABU_100, zeroline=False, automargin=True, fixedrange=True)
    for ubah, judul in ((fig.update_xaxes, judul_x), (fig.update_yaxes, judul_y)):
        if judul:
            ubah(title=dict(text=judul, font=dict(size=13), standoff=10))
    return fig


def tampilkan(fig: go.Figure, key: str, **opsi):
    return st.plotly_chart(fig, key=key, theme=None, config={"displayModeBar": False}, **opsi)


# --- Insight: angkanya dihitung dari data lengkap, jadi tidak berubah mengikuti filter ---------
SEMUA, KEMARAU = ((), (), 1), (8, 9, 10)


def insight(kunci: str, judul: str, sorot: str, keterangan: str, bukti: str, makna: str, batas: str) -> None:
    """Kartu narasi: temuan, angka utama, bukti, artinya bagi pengguna, lalu batasannya."""
    with st.container(key=f"insight_{kunci}", height="stretch"):
        st.html(f'<div class="insight"><div><span>Insight</span><h3>{escape(judul)}</h3><strong>{escape(sorot)}</strong><small>{escape(keterangan)}</small></div>'
                f'<div><p>{escape(bukti)}</p><p><b>Artinya:</b> {escape(makna)}</p><p class="batas">{escape(batas)}</p></div></div>')


def kemarau(pulau_dipilih: str | None = None) -> dict[int, dict]:
    """KPI Agustus-Oktober per tahun, untuk seluruh Indonesia atau satu pulau."""
    data = ambil("query_kpi", ((pulau_dipilih,), (), 1) if pulau_dipilih else SEMUA, KEMARAU)
    return {b["tahun"]: b for b in data.iter_rows(named=True)}


def insight_terkering() -> None:
    d = kemarau()
    a, b = d[2019], d[2023]
    insight("terkering", "Kemarau 2019 adalah yang terkering dalam 10 tahun", f"{angka(a['pct_normal'])}%", "dari rata-rata hujan Agustus–Oktober",
            f"Pada 2019 hujan hanya {angka(a['hujan_mm'])} mm per titik, padahal biasanya {angka(a['hujan_mm'] / a['pct_normal'] * 100)} mm. "
            f"Tahun 2023 menyusul dengan {angka(b['pct_normal'])}%. Dua musim yang kehilangan sekitar sepertiga hujannya terjadi dalam jarak empat tahun.",
            "dalam 10 tahun, kemarau separah ini sudah terjadi 2 kali yaitu pada 2019 dan 2023. Jadi cadangan air dan benih berumur pendek perlu dipersiapkan dengan baik.",
            "Batasan: sepuluh musim belum cukup untuk menyimpulkan bahwa kekeringan makin sering.")


def insight_iod() -> None:
    a, b = kemarau()[2019], kemarau()[2023]
    insight("iod", "Kemarau 2019 sangat kering, padahal El Niño sudah berlalu", tanda(a["dmi"], 2), f"DMI Agustus–Oktober 2019, saat ONI hanya {tanda(a['oni'], 1)}",
            f"El Niño sering dijadikan satu-satunya tanda bahaya. Pada Agustus–Oktober 2019 Samudra Pasifik rata-rata netral, tetapi Samudra Hindia mengalami IOD positif yang kuat, dan hujan tinggal {angka(a['pct_normal'])}%. "
            f"Pada 2023 keduanya positif (ONI {tanda(b['oni'], 1)}, DMI {tanda(b['dmi'], 2)}) dan hujan {angka(b['pct_normal'])}%.",
            "BPBD juga perlu memperhatikan DMI, tidak hanya El Niño. Pada 2019 El Niño sudah lewat, tetapi DMI sedang tinggi dan hujan tetap jauh di bawah biasanya.",
            "Batasan: ini hubungan yang terlihat di data, bukan bukti sebab-akibat.")


def insight_merata() -> None:
    nasional, jawa, bali, papua = (kemarau(p)[2019] for p in (None, "Jawa", "Bali & Nusa Tenggara", "Papua"))
    lama = dict(ambil("query_peta_grid", SEMUA, 2019, KEMARAU).group_by("pulau").agg(pl.col("kering_maks").median()).iter_rows())
    insight("merata", "Rata-rata nasional menyembunyikan wilayah yang hampir tanpa hujan", f"{angka(jawa['pct_normal'])}%", "sisa hujan di Jawa, Agustus–Oktober 2019",
            f"Secara nasional hujan 2019 masih {angka(nasional['pct_normal'])}% dari rata-rata. Namun di Jawa hanya {angka(jawa['pct_normal'])}% dan di Bali & Nusa Tenggara {angka(bali['pct_normal'])}%, "
            f"sedangkan Papua {angka(papua['pct_normal'])}%. Median hari kering berturut-turut {angka(lama['Bali & Nusa Tenggara'])} hari di Bali & Nusa Tenggara, {angka(lama['Jawa'])} hari di Jawa, dan {angka(lama['Papua'])} hari di Papua.",
            "bantuan air sebaiknya didahulukan ke Jawa, Bali, dan Nusa Tenggara. Kalau hanya melihat angka nasional, seseorang bisa mengira keadaannya tidak separah itu.",
            "Batasan: Bali dan Banten hanya punya 2 titik data, DI Yogyakarta 1 titik.")


def insight_berbalik() -> None:
    d, jawa = kemarau("Bali & Nusa Tenggara"), kemarau("Jawa")
    a, b = d[2019], d[2022]
    insight("berbalik", "Bali & Nusa Tenggara berbalik dari hampir tanpa hujan ke dua kali lipat biasanya", f"{angka(a['pct_normal'])}% → {angka(b['pct_normal'])}%",
            "dari rata-rata, Agustus–Oktober 2019 dan 2022",
            f"Hujan musim ini hanya {angka(a['hujan_mm'])} mm per titik pada 2019, lalu {angka(b['hujan_mm'])} mm pada 2022. Biasanya {angka(a['hujan_mm'] / a['pct_normal'] * 100)} mm. "
            f"Jawa mengalami ayunan serupa, dari {angka(jawa[2019]['pct_normal'])}% ke {angka(jawa[2022]['pct_normal'])}%.",
            "petani di sini tidak bisa hanya berpatokan pada hujan rata-rata, karena tiap tahun bisa jauh berbeda. Saat hujan berlebih, airnya sebaiknya ditampung di embung untuk persiapan tahun kering.",
            "Batasan: hujan normalnya kecil, jadi selisih sedikit saja menghasilkan persentase yang besar.")


def insight_model(model: dict, dasar_model: dict) -> None:
    m, d = (json.loads(x["cm_json"]) for x in (model, dasar_model))  # baris: kenyataan, kolom: tebakan
    total, kering = sum(map(sum, m)), sum(m[0])
    tebak_normal, nyata_normal = 100 * sum(b[1] for b in m) / total, 100 * sum(m[1]) / total
    kenal, kenal_dasar = 100 * m[0][0] / kering, 100 * d[0][0] / kering
    menang = model["macro_f1"] > dasar_model["macro_f1"]
    insight("model", "Model terlalu sering menebak normal, jadi bulan kering terlewat" if tebak_normal - nyata_normal > 15 else f"Model mengenali {angka(kenal)}% bulan kering",
            f"{angka(kenal)}%", f"bulan kering yang dikenali model. Tebakan sederhana: {angka(kenal_dasar)}%",
            f"Dari {angka(kering)} bulan kering di data uji, model menangkap {angka(m[0][0])}. Model menebak normal pada {angka(tebak_normal)}% kasus, padahal yang benar-benar normal {angka(nyata_normal)}%. "
            f"Macro-F1 model {angka(model['macro_f1'] * 100, 1)}, tebakan sederhana {angka(dasar_model['macro_f1'] * 100, 1)}.",
            ("hasil ini menunjukkan ada pola yang bisa dipelajari, tetapi tetap perlu didampingi prakiraan BMKG." if menang else
             "model ini masih belum cukup baik untuk dipertimbangkan sebagai alat peringatan dini. Kalau model menebak normal padahal bulan depan kering, petani tidak sempat mempersiapkan diri."),
            f"Batasan: data latih hanya 2016–2022, {angka(model['n_latih'])} bulan-provinsi, dan provinsi yang berdekatan cenderung mirip.")


# --- Peta (dipakai di Ringkasan dan Peta) -------------------------------------------------
def warna_daratan(data: pl.DataFrame) -> dict:
    """Nilai tiap petak 0,5 derajat. Petak tepi pantai yang tidak punya titik memakai nilai titik di sebelahnya, tanpa dirata-rata.

    Petak yang punya titik sendiri tetapi sedang tidak masuk filter dibiarkan kosong, jadi warna Banten tidak menempel ke Lampung.
    """
    asli = {(b["lat"], b["lon"]): b["pct_normal"] for b in data.iter_rows(named=True) if b["pct_normal"] is not None}
    semua = ambil("query_peta_grid", ((), (), 1), tahun, bulan)
    bertitik = set(zip(semua["lat"], semua["lon"]))
    isi = dict(asli)
    for dy, dx in ((0, 0.5), (0, -0.5), (0.5, 0), (-0.5, 0), (0.5, 0.5), (0.5, -0.5), (-0.5, 0.5), (-0.5, -0.5)):
        for (y, x), nilai in asli.items():
            if (y + dy, x + dx) not in bertitik:
                isi.setdefault((y + dy, x + dx), nilai)
    return isi


def ke_petak(data: pl.DataFrame) -> tuple[list, list, list]:
    """Menyusun petak menjadi matriks untuk go.Heatmap."""
    lon, lat, isi = [94 + i * 0.5 for i in range(98)], [-12 + i * 0.5 for i in range(40)], warna_daratan(data)
    return lon, lat, [[isi.get((y, x)) for x in lon] for y in lat]


def rentang_peta(data: pl.DataFrame) -> tuple[list, list]:
    if not (pulau or provinsi):
        return [94, 142], [-12.5, 7]
    return [data["lon"].min() - 1.5, data["lon"].max() + 1.5], [data["lat"].min() - 2.5, data["lat"].max() + 1.5]


def punya_titik(cincin: list, titik: list) -> bool:
    """Apakah ada titik data di dalam pulau ini (aturan ganjil-genap)."""
    for px, py in titik:
        di_dalam = False
        for (x1, y1), (x2, y2) in zip(cincin, cincin[1:] + cincin[:1]):
            if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                di_dalam = not di_dalam
        if di_dalam:
            return True
    return False


@st.cache_data(max_entries=200, show_spinner=False)
def peta_mosaik(data: pl.DataFrame, skala: list, nama: str, disaring: bool) -> str:
    """Peta Ringkasan sebagai SVG: warna per titik data, dipotong tepat di garis pantai."""
    (kiri, kanan), (bawah, atas) = rentang_peta(data)
    if not disaring:
        kiri, kanan, bawah, atas = 94.6, 141.2, -11.4, 6.4
    kurang = max((kanan - kiri) / 2.6 - (atas - bawah), 0) / 2  # wilayah yang sangat lebar tetap punya ruang di atas dan bawah
    bawah, atas = bawah - kurang, atas + kurang

    def jalur(kumpulan: list) -> str:
        return "".join("M" + "L".join(f"{(x - kiri) * 20:.1f},{(atas - y) * 20:.1f}" for x, y in cincin) + "Z" for cincin in kumpulan
                       if any(kiri - 1 < x < kanan + 1 and bawah - 1 < y < atas + 1 for x, y in cincin))

    pulau_utama, latar = daratan()["indonesia"], daratan()["tetangga"]
    if disaring:  # pulau di luar filter digambar samar seperti negara tetangga
        lokasi = list(zip(data["lon"], data["lat"]))
        utama = [punya_titik(cincin, lokasi) for cincin in pulau_utama]
        latar = latar + [c for c, u in zip(pulau_utama, utama) if not u]
        pulau_utama = [c for c, u in zip(pulau_utama, utama) if u]
    petak_data = [(y, x, v) for (y, x), v in warna_daratan(data).items()]
    warna = sample_colorscale(skala, [min(max(v, 0), 200) / 200 for *_, v in petak_data])
    kotak = "".join(f'<path d="M{(x - 0.25 - kiri) * 20:.1f},{(atas - y - 0.25) * 20:.1f}h10v10h-10z" fill="{w}"/>' for (y, x, _), w in zip(petak_data, warna))
    lebar, tinggi = (kanan - kiri) * 20, (atas - bawah) * 20
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lebar:.0f} {tinggi:.0f}"><defs><path id="p" d="{jalur(pulau_utama)}"/><clipPath id="c"><use href="#p"/></clipPath>'
           f'<linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{tinggi:.0f}"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
           '<stop offset=".25" stop-color="#fff" stop-opacity=".13"/><stop offset=".85" stop-color="#fff" stop-opacity=".13"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
           f'<path d="{jalur(latar)}" fill="url(#g)"/>'
           '<use href="#p" y="7" fill="#000" fill-opacity=".34"/><use href="#p" fill="#98A2B3"/>'
           f'<g clip-path="url(#c)" stroke="#000" stroke-opacity=".13" stroke-width=".7">{kotak}</g>'
           '<use href="#p" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width=".9" stroke-linejoin="round"/></svg>')
    return f'<img src="data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}" alt="Peta hujan {escape(nama)} dalam persen dari rata-rata">'


def petak(data: pl.DataFrame, legenda: bool) -> go.Heatmap:
    x, y, z = ke_petak(data)
    return go.Heatmap(
        x=x, y=y, z=z, colorscale=SKALA, zmin=0, zmax=200, xgap=0.7, ygap=0.7, hoverongaps=False, showscale=legenda,
        hovertemplate="%{z:.0f}% dari rata-rata<extra></extra>",
        colorbar=dict(orientation="h", x=0.02, xanchor="left", y=0.04, yanchor="bottom", lenmode="pixels", len=180, thickness=8,
                      tickvals=[0, 100, 200], ticktext=["0%", "100%", "200%+"], outlinewidth=0, tickangle=0,
                      title=dict(text="Hujan, % dari rata-rata", side="top", font=dict(size=13))))


def gaya_peta(fig: go.Figure, data: pl.DataFrame, tinggi: int) -> go.Figure:
    rapikan(fig, tinggi, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, dragmode=False)
    rentang_x, rentang_y = rentang_peta(data)
    sumbu = dict(visible=False, automargin=False)
    fig.update_xaxes(**sumbu, range=rentang_x)
    fig.update_yaxes(**sumbu, range=rentang_y, scaleanchor="x")
    pantai = garis_pantai()
    fig.add_shape(type="path", path=pantai["indonesia"], fillcolor="#DDE2E8", line_width=0, layer="below")
    # Laut digambar di atas petak dengan lubang berbentuk daratan, jadi warna berhenti tepat di garis pantai
    fig.add_shape(type="path", path="M60,-40L180,-40L180,40L60,40Z" + pantai["indonesia"], fillrule="evenodd", fillcolor=LAUT, line_width=0, layer="above")
    fig.add_shape(type="path", path=pantai["tetangga"], fillcolor="#EEF1F4", line=dict(color="#E4E7EC", width=0.8), layer="above")
    fig.add_shape(type="path", path=pantai["indonesia"], line=dict(color="#8A94A6", width=0.8), layer="above")
    return fig


# --- Halaman ------------------------------------------------------------------------------
def kalimat_iklim(enso: str, iod: str) -> str:
    """Menerangkan arti fase ENSO dan IOD tanpa mengklaim keduanya sebagai penyebab pasti."""
    kurang = [f for f in (enso, iod) if f in ("El Niño", "IOD positif")]
    tambah = [f for f in (enso, iod) if f in ("La Niña", "IOD negatif")]
    if kurang and tambah:
        return f"{kurang[0]} dan {tambah[0]} terjadi bersamaan, dan pengaruhnya berlawanan."
    if kurang or tambah:
        return f"Saat itu terjadi {' dan '.join(kurang or tambah)}, yang biasanya {'mengurangi' if kurang else 'menambah'} hujan di Indonesia."
    return "ENSO dan IOD sama-sama netral saat itu."


def kekuatan(persen: float) -> float:
    """0 sampai 1: seberapa jauh hujan dari batas suasananya. Dipakai untuk kecepatan dan kepekatan latar.

    Pangkat 0,4 dipakai pada suasana ekstrem karena selisih kecil di dekat batas (misalnya 70% dan 65%) juga harus terlihat.
    """
    nilai = {"gurun": max((70 - persen) / 70, 0) ** 0.4, "kering": (85 - persen) / 15, "normal": 0.0,
             "hujan": (persen - 115) / 5, "badai": max((persen - 120) / 80, 0) ** 0.4}[suasana]
    return round(min(max(nilai, 0), 1), 1)


@st.cache_data
def gaya_adegan(nama: str, bergerak: bool, kuat: float) -> str:
    """Gambar untuk satu suasana, dikirim sebagai variabel CSS. Tata letak dan geraknya ada di aset/gaya.css."""
    def baca(berkas: str) -> str:
        svg = (ASET / "adegan" / f"{berkas}.svg").read_text(encoding="utf-8")
        # Gerak pohon dan riak air ada di dalam <style> gambarnya, jadi cukup dibuang saat latar dibuat diam
        if not bergerak:
            return quote(re.sub(r"<style>.*?</style>|<ellipse class=.r.*?/>", "", svg))
        svg = re.sub(r"animation:g ([\d.]+)s", lambda m: f"animation:g {float(m[1]) * (1 - 0.5 * kuat):.2f}s", svg)
        return quote(re.sub(r"rotate\((-?[\d.]+)deg\)", lambda m: f"rotate({float(m[1]) * (1 + 1.4 * kuat):.2f}deg)", svg))
    langit = {"normal": "cerah", "hujan": "hujan", "badai": "badai"}.get(nama)
    gambar = {"tanah": nama, "awan": f"awan_{langit}" if langit else None, "petir": "petir" if nama == "badai" else None,
              "tetes": "tetes" if nama in ("hujan", "badai") else None, "debu": "debu" if nama in ("gurun", "kering") else None,
              "pasir": "pasir" if nama in ("gurun", "kering") else None,
              "dinding": "dinding" if nama == "gurun" else None, "pusaran": "pusaran" if nama == "gurun" and kuat >= 0.6 else None,
              "layang": "layang" if nama == "normal" else None, "layang2": "layang2" if nama == "normal" else None}
    isi = "".join(f'--{k}: url("data:image/svg+xml,{baca(v)}");'
                  for k, v in gambar.items() if v)
    return f"<style>:root {{ {isi} }}</style>"


def adegan() -> None:
    """Lanskap di belakang isi. Hanya hiasan, jadi disembunyikan dari pembaca layar."""
    lapisan = {"gurun": "matahari pasir pasir2 dinding debu" + (" pusaran" if kuat >= 0.6 else ""), "kering": "matahari pasir debu", "normal": "matahari awan awan2 awan3 layang layang2",
               "hujan": "awan awan2 awan3 tetes tetes2", "badai": "awan awan2 awan3 kilat petir petir2 tetes tetes2"}[suasana]
    depan = [k for k in lapisan.split() if k.startswith(("tetes", "debu", "layang", "pusaran"))]
    belakang = [k for k in lapisan.split() if k not in depan]
    urut = "".join(f'<i class="{k}"></i>' for k in [*belakang, "tanah", *depan])
    st.html(f'<div class="adegan {suasana}{"" if bergerak else " diam"}" style="--kuat:{kuat}" aria-hidden="true">{urut}</div>')


def sorotan() -> None:
    """Panel utama: satu temuan besar di kiri, peta Indonesia di kanan."""
    persen, titik = kini["pct_normal"], ambil("query_peta_grid", wilayah, tahun, bulan)
    kelas = sifat_hujan(persen)[1]
    beda = angka(abs(persen - 100))
    judul = {"kering": f"{beda}% lebih kering", "basah": f"{beda}% lebih basah"}.get(kelas, "Mendekati biasanya")
    with st.container(key="sorot"):
        kiri, kanan = st.columns([5, 7], gap="medium", vertical_alignment="center")
        with kiri:
            st.html(f'<div class="temuan"><p>{escape(nama_wilayah[0].upper() + nama_wilayah[1:])}, {musim} {tahun}</p><h2>{judul}</h2>'
                    f'<p class="jelas">Hujan {angka(kini["hujan_mm"])} mm per titik. Biasanya {angka(kini["hujan_mm"] / persen * 100)} mm. '
                    f'{kalimat_iklim(*nama_fase(kini["oni"], kini["dmi"]))}</p></div>')
            st.page_link(DAFTAR_HALAMAN[1], label="Lihat peta lengkap", icon=":material/arrow_forward:", icon_position="right")
        with kanan:
            st.html(f'<p class="legenda">{legenda}. Warna per titik data, sekitar 55 km.</p>')
            st.html(f'<div class="mosaik">{peta_mosaik(titik, skala, nama_wilayah, bool(pulau or provinsi))}</div>')


def halaman_ringkasan() -> None:
    sorotan()
    enso, iod = nama_fase(kini["oni"], kini["dmi"])
    with st.container(key="baris_kpi"):
        k = st.columns(4, gap="medium")
    with k[0]:
        beda = f"{tanda_ascii(kini['hujan_mm'] - lalu['hujan_mm'])} mm dari {tahun - 1}" if lalu else "awal data"
        kartu_metrik("hujan", "Hujan per titik", f"{angka(kini['hujan_mm'])} mm", beda, grafik_mini("hujan_mm", 0), "normal" if lalu else "off",
                     f"Total hujan {musim}, rata-rata semua titik. Lencana: selisih dari {tahun - 1}." if lalu else None)
    with k[1]:
        beda = f"{tanda_ascii(kini['pct_titik_kering'] - lalu['pct_titik_kering'], 1)} poin dari {tahun - 1}" if lalu else "awal data"
        kartu_metrik("kering", "Titik kering ≥ 30 hari", f"{angka(kini['pct_titik_kering'], 1)}%", beda, grafik_mini("pct_titik_kering", 1), "inverse" if lalu else "off",
                     "Persentase titik yang pernah kering (< 1 mm per hari) 30 hari berturut-turut pada musim ini. Lencana: selisih dari tahun sebelumnya.")
    with k[2]:
        kartu_metrik("pasifik", "ONI, Samudra Pasifik", tanda(kini["oni"], 1), enso, grafik_mini("oni", 1), {"El Niño": "red", "La Niña": "blue"}.get(enso, "off"),
                     "Rata-rata musim. +0,5 ke atas: El Niño. −0,5 ke bawah: La Niña.")
    with k[3]:
        kartu_metrik("hindia", "DMI, Samudra Hindia", tanda(kini["dmi"], 2), iod, grafik_mini("dmi", 2), {"IOD positif": "red", "IOD negatif": "blue"}.get(iod, "off"),
                     "Rata-rata musim. +0,4 ke atas: IOD positif, biasanya mengurangi hujan di Indonesia.")

    urut = kpi.sort("pct_normal")
    peringkat = urut["tahun"].to_list().index(tahun) + 1
    kiri, kanan = st.columns([7, 5], gap="medium")
    with kiri, st.container(key="kartu_bulanan", height="stretch"):
        per_bulan = tren.filter(pl.col("bulan").dt.year() == tahun)
        di_bawah = per_bulan.filter(pl.col("hujan_mm") < pl.col("normal_mm")).height
        kepala(f"{di_bawah} dari 12 bulan di {tahun} lebih kering dari biasanya", f"Batang berwarna: {musim}. Garis pendek: rata-rata 2016–2025.")
        data = tren.filter(pl.col("bulan").dt.year() == tahun)
        warna = [(KERING if h < n else BASAH) if m + 1 in bulan else ABU_200
                 for m, (h, n) in enumerate(data.select("hujan_mm", "normal_mm").rows())]
        fig = go.Figure(go.Bar(x=BULAN, y=data["hujan_mm"].to_list(), marker_color=warna, width=0.42, name="Hujan",
                               hovertemplate="%{x}: %{y:.0f} mm<extra></extra>"))
        fig.add_scatter(x=BULAN, y=data["normal_mm"].to_list(), mode="markers", name="Rata-rata",
                        marker=dict(symbol="line-ew", size=16, line=dict(color=ABU_800, width=2)),
                        hovertemplate="Rata-rata %{x}: %{y:.0f} mm<extra></extra>")
        tampilkan(rapikan(fig, 330, "Bulan", "Hujan (mm)", showlegend=False, yaxis=dict(nticks=6)), "bulanan")
    with kanan, st.container(key="kartu_urut", height="stretch"):
        sebutan = "yang terkering" if peringkat == 1 else "yang terbasah" if peringkat == 10 else f"terkering ke-{peringkat}"
        kepala(f"{tahun} adalah {sebutan} dari 10 tahun", f"Hujan {musim}, persen dari rata-rata")
        fig = go.Figure(go.Bar(
            y=[str(t) for t in urut["tahun"]], x=urut["pct_normal"].to_list(), orientation="h", width=0.6,
            marker_color=[(KERING if v < 100 else BASAH) if t == tahun else ABU_200 for t, v in urut.select("tahun", "pct_normal").rows()],
            text=[f"{v:.0f}%" for v in urut["pct_normal"]], textposition="outside", textfont=dict(color=ABU_800), cliponaxis=False,
            hovertemplate="%{y}: %{x:.0f}% dari rata-rata<extra></extra>"))
        rapikan(fig, 330, "Persen dari rata-rata", "Tahun", yaxis=dict(type="category", autorange="reversed", showgrid=False),
                xaxis=dict(showticklabels=False, showline=False, range=[0, max(urut["pct_normal"].max() * 1.15, 120)]))
        fig.add_vline(x=100, line=dict(color=ABU_300, dash="dot", width=1.5), layer="below")
        tampilkan(fig, "urut_tahun")

    kiri, kanan = st.columns([8, 4], gap="medium")
    with kiri, st.container(key="kartu_tren", height="stretch"):
        tiga = [str(t) for t in urut["tahun"].head(3)]
        kepala(f"Tiga musim terkering: {tiga[0]}, {tiga[1]}, dan {tiga[2]}", f"Hujan per bulan selama 10 tahun, {nama_wilayah}. Bagian abu-abu adalah {tahun}.")
        fig = go.Figure(go.Scatter(x=tren["bulan"].to_list(), y=tren["normal_mm"].to_list(), name="Rata-rata", mode="lines",
                                   line=dict(color=ABU_300, width=2), hovertemplate="Rata-rata: %{y:.0f} mm<extra></extra>"))
        fig.add_scatter(x=tren["bulan"].to_list(), y=tren["hujan_mm"].to_list(), name="Hujan", mode="lines",
                        line=dict(color=BASAH, width=2.2), fill="tozeroy",
                        fillgradient=dict(type="vertical", colorscale=[[0, "rgba(21,112,239,0)"], [1, "rgba(21,112,239,.22)"]]),
                        hovertemplate="Hujan: %{y:.0f} mm<extra></extra>")
        fig.add_vrect(x0=f"{tahun}-01-01", x1=f"{tahun}-12-31", fillcolor=ABU_800, opacity=0.06, line_width=0)
        tampilkan(rapikan(fig, 430, "Tahun", "Hujan (mm)", hovermode="x unified", margin=dict(l=0, r=0, t=34, b=0), xaxis=dict(hoverformat="%m/%Y", dtick="M12", tickformat="%Y"),
                          yaxis=dict(nticks=6, rangemode="tozero")), "sepuluh_tahun")
    with kanan:
        insight_terkering()

    detail = ambil("query_tabel_detail", wilayah, tahun, bulan)
    kelas = [sifat_hujan(v)[0] for v in detail["pct_normal"]]
    with st.container(key="kartu_tabel"):
        kepala(f"{kelas.count('Bawah normal')} dari {len(kelas)} provinsi di bawah normal", f"{musim} {tahun}, delapan yang terkering. Selengkapnya di halaman Data.")
        st.html(tabel_provinsi(detail.head(8)))


def daftar_provinsi(data: pl.DataFrame) -> str:
    """Nama provinsi, batang 0-200%, dan persennya. Garis tengah batang = rata-rata."""
    return '<div class="daftar">' + "".join(
        f'<div class="item"><div><b>{escape(singkat(b["provinsi"]))}</b><small>{angka(b["hujan_mm"])} mm</small></div>'
        f'<div class="jalur"><i style="width:{min(b["pct_normal"], 200) / 2:.0f}%;background:{KERING if b["pct_normal"] < 100 else BASAH}"></i></div>'
        f'<div class="angka">{angka(b["pct_normal"])}%</div></div>' for b in data.iter_rows(named=True)) + "</div>"


def tabel_provinsi(data: pl.DataFrame) -> str:
    baris = "".join(
        f'<tr><td><b>{escape(singkat(b["provinsi"]))}</b><small>{escape(b["pulau"])}</small></td>'
        f'<td class="kanan">{angka(b["hujan_mm"])} mm</td><td class="kanan">{angka(b["pct_normal"])}%</td>'
        f'<td class="kanan">{b["kering_maks"]} hari</td><td class="kanan">{b["n_titik"]}</td><td>{lencana(*sifat_hujan(b["pct_normal"]))}</td></tr>'
        for b in data.iter_rows(named=True))
    return ('<div class="gulir"><table class="tabel"><thead><tr><th>Provinsi</th><th class="kanan">Hujan</th><th class="kanan">Dari rata-rata</th>'
            '<th class="kanan">Kering terpanjang</th><th class="kanan">Titik data</th><th>Sifat hujan</th></tr></thead><tbody>' + baris + "</tbody></table></div>")


def halaman_peta() -> None:
    if st.toggle(f"Putar peta Januari sampai Desember {tahun}", key="animasi"):
        with st.container(key="kartu_animasi"):
            kepala(f"Perjalanan {tahun} dari bulan ke bulan", "Tekan Putar, atau geser ke bulan tertentu.")
            data = ambil("query_peta_animasi", wilayah, tahun)
            bingkai = [go.Frame(name=BULAN[m - 1], data=[petak(data.filter(pl.col("bulan_ke") == m), True)]) for m in range(1, 13)]
            fig = gaya_peta(go.Figure(data=bingkai[0].data, frames=bingkai), data, 600)
            putar = dict(frame=dict(duration=650, redraw=True), transition=dict(duration=0), fromcurrent=True)
            fig.update_layout(
                margin=dict(l=0, r=0, t=0, b=76),
                updatemenus=[dict(type="buttons", direction="left", x=0.015, y=-0.02, xanchor="left", yanchor="top", showactive=False,
                                  bgcolor="#FFFFFF", bordercolor=ABU_300, font=dict(color=ABU_800, size=14),
                                  buttons=[dict(label="Putar", method="animate", args=[None, putar]),
                                           dict(label="Jeda", method="animate", args=[[None], dict(mode="immediate", frame=dict(duration=0))])])],
                sliders=[dict(x=0.2, len=0.77, y=-0.01, currentvalue=dict(visible=False), font=dict(color=ABU_500), pad=dict(t=6),
                              bgcolor=ABU_200, activebgcolor=BASAH, bordercolor=ABU_200, tickcolor=ABU_300,
                              steps=[dict(label=b, method="animate", args=[[b], dict(mode="immediate", frame=dict(duration=0, redraw=True))]) for b in BULAN])])
            with st.container(key="bingkai_peta"):
                tampilkan(fig, "peta_animasi")
    else:
        peta_klik()
    insight_merata()
    ringkasan_peta()


def ringkasan_peta() -> None:
    """Baris kartu di bawah peta: provinsi terkering, terbasah, dan sebaran titik."""
    detail = ambil("query_tabel_detail", wilayah, tahun, bulan)
    titik = ambil("query_peta_grid", wilayah, tahun, bulan)["pct_normal"].drop_nulls()
    keterangan = f"{musim} {tahun}, garis tengah = rata-rata"
    if len(detail) > 9:
        a, b, c = st.columns(3, gap="medium")
        with a, st.container(key="kartu_terkering", height="stretch"):
            kepala("Lima provinsi terkering", keterangan)
            st.html(daftar_provinsi(detail.head(5)))
        with b, st.container(key="kartu_terbasah", height="stretch"):
            kepala("Lima provinsi terbasah", keterangan)
            st.html(daftar_provinsi(detail.tail(5).reverse()))
    else:  # wilayah kecil: satu daftar, supaya provinsi yang sama tidak muncul dua kali
        a, c = st.columns([2, 1], gap="medium")
        with a, st.container(key="kartu_terkering", height="stretch"):
            kepala("Provinsi, terkering di atas", keterangan)
            st.html(daftar_provinsi(detail))
    with c, st.container(key="kartu_sebaran", height="stretch"):
        jumlah = [titik.filter(titik < 85).len(), titik.filter((titik >= 85) & (titik <= 115)).len(), titik.filter(titik > 115).len()]
        kepala(f"Sebaran {len(titik)} titik", "Jumlah titik menurut persen dari rata-rata")
        kelompok = titik.clip(0, 299).to_frame().select((pl.col("pct_normal") // 20).cast(pl.Int32).alias("k")).group_by("k").len()
        isi = dict(kelompok.iter_rows())
        fig = go.Figure(go.Bar(x=[k * 20 + 10 for k in range(15)], y=[isi.get(k, 0) for k in range(15)], width=15,
                               marker_color=[KERING if k < 4 else "#98A2B3" if k < 6 else BASAH for k in range(15)],
                               customdata=[f"{k * 20}–{k * 20 + 20}%" for k in range(15)], hovertemplate="%{customdata}: %{y} titik<extra></extra>"))
        fig.add_vline(x=100, line=dict(color=ABU_800, dash="dot", width=1.5))
        tampilkan(rapikan(fig, 220, "Hujan, persen dari rata-rata", "Jumlah titik", barcornerradius=3, xaxis=dict(tickvals=[0, 100, 200, 300], ticktext=["0%", "100%", "200%", "300%+"]), yaxis=dict(nticks=4)), "sebaran")
        st.html('<div class="chip-baris">' + lencana(f"{jumlah[0]} bawah normal", "kering") + lencana(f"{jumlah[1]} normal")
                + lencana(f"{jumlah[2]} atas normal", "basah") + "</div>")


@st.fragment
def peta_klik() -> None:
    """Klik petak hanya menjalankan ulang bagian ini, bukan seluruh halaman."""
    data = ambil("query_peta_grid", wilayah, tahun, bulan)
    terpilih = st.session_state.get("grid_terpilih")
    if terpilih not in data["grid_id"]:
        terpilih = data.sort("kering_maks", descending=True)["grid_id"][0]
    lokasi = data.filter(pl.col("grid_id") == terpilih).row(0, named=True)
    kiri, kanan = st.columns([8, 4], gap="medium")
    with kiri, st.container(key="kartu_peta", height="stretch"):
        kering_n = data.filter(pl.col("pct_normal") < 85).height
        kepala(f"{kering_n} dari {len(data)} titik di bawah normal", f"Hujan {musim} {tahun}. Satu petak mewakili satu titik data, sekitar 55 km. Pantai tanpa titik mengikuti titik terdekat. Klik petak untuk melihat riwayatnya.")
        fig = go.Figure(petak(data, legenda=True))
        fig.data[0].hoverinfo, fig.data[0].hovertemplate = "skip", None
        fig.add_scatter(
            x=data["lon"].to_list(), y=data["lat"].to_list(), mode="markers",
            marker=dict(symbol="square", size=34 if pulau or provinsi else 13, color="rgba(0,0,0,0)"),
            customdata=data.select("grid_id", "provinsi", "pct_normal", "kering_maks", "hujan_mm").rows(),
            hovertemplate="<b>%{customdata[1]}</b><br>Hujan %{customdata[4]:.0f} mm, %{customdata[2]:.0f}% dari rata-rata"
                          "<br>Kering terpanjang %{customdata[3]} hari<extra></extra>")
        gaya_peta(fig, data, 520)
        fig.add_shape(type="circle", x0=lokasi["lon"] - 0.55, x1=lokasi["lon"] + 0.55, y0=lokasi["lat"] - 0.55, y1=lokasi["lat"] + 0.55,
                      line=dict(color=ABU_800, width=2.5), layer="above")
        with st.container(key="bingkai_peta"):
            klik = tampilkan(fig, "peta", on_select="rerun", selection_mode="points")
        titik = [t for t in (klik.selection.points if klik else []) if t.get("customdata")]
        if titik and titik[0]["customdata"][0] != terpilih:
            st.session_state["grid_terpilih"] = titik[0]["customdata"][0]
            st.rerun(scope="fragment")
    with kanan, st.container(key="kartu_titik", height="stretch"):
        seri = ambil("query_seri_grid", terpilih, bulan)
        lintang = f"{angka(abs(lokasi['lat']), 1)}° {'LS' if lokasi['lat'] < 0 else 'LU'}"
        kepala(singkat(lokasi["provinsi"]), f"Titik {lintang}, {angka(lokasi['lon'], 1)}° BT")
        persen = lokasi["pct_normal"] or 0
        st.html(f'<div>{lencana(*sifat_hujan(persen))}</div>')
        fig = go.Figure(go.Bar(
            x=seri["tahun"].to_list(), y=seri["hujan_mm"].to_list(), width=0.5,
            marker_color=[(KERING if persen < 100 else BASAH) if t == tahun else ABU_200 for t in seri["tahun"]],
            hovertemplate="%{x}: %{y:.0f} mm<extra></extra>"))
        fig.add_hline(y=seri["normal_mm"][0], line=dict(color=ABU_800, dash="dot", width=1.5))
        tampilkan(rapikan(fig, 280, "Tahun", "Hujan (mm)", xaxis=dict(tickvals=[2016, 2019, 2022, 2025]), yaxis=dict(nticks=5)), "seri_titik")
        st.caption(f"Hujan {musim} per tahun (mm). Garis titik-titik: rata-rata.")
        st.html(f'<table class="tabel"><tr><td>Hujan {tahun}</td><td class="kanan"><b>{angka(lokasi["hujan_mm"])} mm</b></td></tr>'
                f'<tr><td>Dari rata-rata</td><td class="kanan"><b>{angka(persen)}%</b></td></tr>'
                f'<tr><td>Kering terpanjang</td><td class="kanan"><b>{lokasi["kering_maks"]} hari</b></td></tr></table>')


@st.cache_data(ttl="1h", show_spinner="Menghitung korelasi...")
def korelasi_jeda() -> pl.DataFrame:
    """Korelasi terkuat ONI dan DMI dengan anomali hujan tiap pulau, jeda 0-6 bulan (src/queries.py)."""
    def hitung() -> pl.DataFrame:
        con = queries.get_koneksi(use_httpfs=queries._resolve_base(None).startswith("hf://"))
        try:
            return queries.hitung_korelasi_lag(queries.query_tren_bulanan(con), queries.query_indeks_iklim(con), max_lag=6)
        finally:
            con.close()
    return jalankan(hitung).with_columns(pl.col("pulau").replace(kueri.NAMA_PULAU))


def halaman_tren() -> None:
    with st.container(key="kartu_garis"):
        per_tahun = tren.with_columns(pl.col("bulan").dt.year().alias("tahun"))
        ini = per_tahun.filter(pl.col("tahun") == tahun)
        di_bawah = ini.filter(pl.col("hujan_mm") < pl.col("normal_mm")).height
        kepala(f"Pada {di_bawah} dari 12 bulan, hujan {tahun} di bawah rata-rata", f"mm per titik, {nama_wilayah}, dibandingkan tahun lain")
        fig = go.Figure()
        lain = [t for t in range(2016, 2026) if t != tahun]
        for t in lain:
            fig.add_scatter(x=BULAN, y=per_tahun.filter(pl.col("tahun") == t)["hujan_mm"].to_list(), mode="lines", name="Tahun lain",
                            legendgroup="lain", showlegend=t == lain[0], line=dict(color=ABU_300, width=1.4), hovertemplate=f"{t}, %{{x}}: %{{y:.0f}} mm<extra></extra>")
        fig.add_scatter(x=BULAN, y=per_tahun.filter(pl.col("tahun") == 2016)["normal_mm"].to_list(), mode="lines", name="Rata-rata",
                        line=dict(color=ABU_800, width=2, dash="dot"), hovertemplate="Rata-rata, %{x}: %{y:.0f} mm<extra></extra>")
        fig.add_scatter(x=BULAN, y=per_tahun.filter(pl.col("tahun") == tahun)["hujan_mm"].to_list(), mode="lines+markers", name=str(tahun),
                        line=dict(color=BASAH, width=3), marker=dict(size=7, color="#FFFFFF", line=dict(color=BASAH, width=2)),
                        hovertemplate=f"{tahun}, %{{x}}: %{{y:.0f}} mm<extra></extra>")
        tampilkan(rapikan(fig, 380, "Bulan", "Hujan (mm)", margin=dict(l=0, r=0, t=36, b=0), yaxis=dict(nticks=6)), "garis_tahun")

    sorot = dict(x0=f"{tahun}-01-01", x1=f"{tahun}-12-31", fillcolor=ABU_800, opacity=0.06, line_width=0)
    with st.container(key="kartu_selisih"):
        ekstrem = ini.sort("pct_normal").row(0, named=True)
        ke = "di bawah" if ekstrem["pct_normal"] < 100 else "di atas"
        kepala(f"Selisih terkering di {tahun}: {NAMA_BULAN[ekstrem['bulan'].month - 1]}, {angka(abs(ekstrem['pct_normal'] - 100))}% {ke} rata-rata",
               "Selisih hujan dari rata-rata, persen per bulan. Jingga lebih kering, biru lebih basah.")
        selisih = (tren["pct_normal"] - 100).to_list()
        fig = go.Figure(go.Bar(x=tren["bulan"].to_list(), y=selisih, marker_color=[KERING if s < 0 else BASAH for s in selisih],
                               hovertemplate="%{x|%m/%Y}: %{y:+.0f}%<extra></extra>"))
        fig.add_vrect(**sorot)
        tampilkan(rapikan(fig, 280, "Tahun", "Selisih (%)", barcornerradius=2, bargap=0.25, xaxis=dict(dtick="M12", tickformat="%Y"), yaxis=dict(nticks=5)), "selisih")
    kiri, kanan = st.columns([8, 4], gap="medium")
    with kiri, st.container(key="kartu_iklim", height="stretch"):
        puncak = {k: max(ini[k].to_list(), key=abs) for k in ("oni", "dmi")}
        kepala(f"Di {tahun}, ONI mencapai {tanda(puncak['oni'], 1)} dan DMI {tanda(puncak['dmi'], 2)}", "Suhu laut, °C. ONI di atas +0,5 berarti El Niño; DMI di atas +0,4 berarti IOD positif.")
        fig = go.Figure()
        for kolom, warna in (("oni", WARNA_ONI), ("dmi", WARNA_DMI)):
            fig.add_scatter(x=tren["bulan"].to_list(), y=tren[kolom].to_list(), name=kolom.upper(), line=dict(color=warna, width=2.4),
                            hovertemplate=f"{kolom.upper()} %{{x|%m/%Y}}: %{{y:+.2f}}<extra></extra>")
        fig.add_hline(y=0, line=dict(color=ABU_300, width=1))
        fig.add_vrect(**sorot)
        tampilkan(rapikan(fig, 430, "Tahun", "Indeks (°C)", margin=dict(l=0, r=0, t=36, b=0), xaxis=dict(dtick="M12", tickformat="%Y"), yaxis=dict(nticks=6)), "iklim")
    with kanan:
        insight_iod()

    with st.container(key="kartu_korelasi"):
        korelasi = korelasi_jeda()
        r = {(b["pulau"], b["indeks"]): b for b in korelasi.iter_rows(named=True)}
        urutan = sorted({p for p, _ in r}, key=lambda p: r[p, "DMI"]["korelasi"] or 0)
        lebih_erat = sum(abs(r[p, "DMI"]["korelasi"] or 0) > abs(r[p, "ONI"]["korelasi"] or 0) for p in urutan)
        kepala(f"Hujan lebih erat hubungannya dengan DMI daripada ONI di {lebih_erat} dari {len(urutan)} pulau",
               "Korelasi dengan anomali hujan bulanan 2016–2025. Dicoba jeda 0–6 bulan, yang ditampilkan jeda terkuat; tanpa tanda kurung berarti tanpa jeda. Negatif berarti indeks naik, hujan turun. Tidak mengikuti filter.")
        fig = go.Figure()
        for indeks, warna in (("ONI", WARNA_ONI), ("DMI", WARNA_DMI)):
            nilai = [r[p, indeks] for p in urutan]
            fig.add_bar(y=urutan, x=[b["korelasi"] for b in nilai], name=indeks, orientation="h", marker_color=warna, width=0.36,
                        text=[tanda(b["korelasi"], 2) + (f" ({b['lag_terbaik']} bln)" if b["lag_terbaik"] else "") for b in nilai], textposition="outside", cliponaxis=False,
                        customdata=[b["lag_terbaik"] for b in nilai], hovertemplate="%{y}: %{x:.2f}, jeda %{customdata} bulan<extra>" + indeks + "</extra>")
        fig.add_vline(x=0, line=dict(color=ABU_300, width=1))
        tampilkan(rapikan(fig, 460, "Korelasi (−1 sampai +1)", "Pulau", barmode="group", margin=dict(l=0, r=0, t=36, b=0), xaxis=dict(range=[-0.95, 0.75]),
                          yaxis=dict(autorange="reversed", showgrid=False), legend=dict(traceorder="normal")), "korelasi")


def halaman_provinsi() -> None:
    detail = ambil("query_tabel_detail", wilayah, tahun, bulan)
    urutan = detail["provinsi"].to_list()
    label = [f"{singkat(p)} ({n})" for p, n in zip(urutan, detail["n_titik"])]
    tinggi = max(220, 60 + 24 * len(label))
    kiri, kanan = st.columns([7, 5], gap="medium")
    with kiri, st.container(key="kartu_panas", height="stretch"):
        kepala(f"Setiap bulan di {tahun}", "Persen dari rata-rata. Angka dalam kurung: jumlah titik data.")
        nilai = {(b["provinsi"], b["bulan_ke"]): b["pct_normal"] for b in ambil("query_heatmap_anomali", wilayah, tahun).iter_rows(named=True)}
        fig = go.Figure(go.Heatmap(x=BULAN, y=label, z=[[nilai.get((p, m)) for m in range(1, 13)] for p in urutan], colorscale=SKALA, zmin=0, zmax=200,
                                   xgap=3, ygap=3, showscale=False, hovertemplate="%{y}, %{x}: %{z:.0f}%<extra></extra>"))
        rapikan(fig, tinggi + 20, "Bulan", "Provinsi", yaxis=dict(autorange="reversed"), xaxis=dict(side="top", showline=False))
        tampilkan(fig, "panas")
    with kanan, st.container(key="kartu_peringkat", height="stretch"):
        kepala(f"{singkat(urutan[0])} paling kering, {angka(detail['pct_normal'][0])}% dari rata-rata",
               f"Hujan {musim} {tahun}, persen dari rata-rata. {singkat(urutan[0])} punya {detail['n_titik'][0]} titik data.")
        fig = go.Figure(go.Bar(y=[singkat(p) for p in urutan], x=detail["pct_normal"].to_list(), orientation="h", width=0.55,
                               marker_color=[KERING if v < 100 else BASAH for v in detail["pct_normal"]],
                               text=[f"{v:.0f}%" for v in detail["pct_normal"]], textposition="outside", textfont=dict(color=ABU_800), cliponaxis=False,
                               hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
        rapikan(fig, tinggi + 20, "Persen dari rata-rata", "Provinsi", yaxis=dict(autorange="reversed"), xaxis=dict(showticklabels=False, showline=False, range=[0, max(detail["pct_normal"].max() * 1.18, 120)]))
        fig.add_vline(x=100, line=dict(color=ABU_300, dash="dot", width=1.5), layer="below")
        tampilkan(fig, "peringkat")
    kiri, kanan = st.columns([7, 5], gap="medium")
    with kiri, st.container(key="kartu_kotak", height="stretch"):
        titik = ambil("query_peta_grid", wilayah, tahun, bulan)
        median = titik.group_by("pulau").agg(pl.col("kering_maks").median()).sort("kering_maks", "pulau")
        kepala(f"{median['pulau'][-1]} paling lama kering, median {angka(median['kering_maks'][-1])} hari",
               f"Hari berturut-turut dengan hujan kurang dari 1 mm per titik, {musim} {tahun}")
        fig = go.Figure()
        for nama in median["pulau"]:
            fig.add_box(x=titik.filter(pl.col("pulau") == nama)["kering_maks"].to_list(), name=nama, boxpoints="outliers",
                        line=dict(color=KERING, width=1.8), fillcolor="#FEF1E7", marker=dict(size=5), showlegend=False)
        rapikan(fig, max(90 + 50 * len(fig.data), 260), "Hari kering berturut-turut", "Pulau", xaxis=dict(showgrid=True, gridcolor=ABU_100))
        tampilkan(fig, "kotak")
    with kanan:
        insight_berbalik()


def halaman_prakiraan() -> None:
    metrik = ambil("query_metrik_model")
    if metrik.is_empty():
        with st.container(key="kartu_prakiraan"):
            kepala("Hasil model belum tersedia", "Grafik muncul di sini setelah model selesai dilatih dan hasilnya diunggah.")
        return
    dasar_model, model = (metrik.filter(pl.col("model").str.starts_with("Baseline") == b).row(0, named=True) for b in (True, False))
    selisih = model["macro_f1"] - dasar_model["macro_f1"]
    kiri, kanan = st.columns([7, 5], gap="medium")
    with kiri, st.container(key="kartu_metrik_model", height="stretch"):
        kepala("Model lebih baik dari tebakan sederhana" if selisih > 0 else "Model belum mengalahkan tebakan sederhana",
               f"Diuji pada {angka(model['n_uji'])} bulan-provinsi, 2023–2025. Tebakan sederhana: bulan depan sama dengan bulan ini.")
        fig = go.Figure()
        for nama, isi, warna in (("Tebakan sederhana", dasar_model, "#98A2B3"), ("Model", model, ABU_800)):
            nilai = [isi["akurasi"] * 100, isi["macro_f1"] * 100]
            fig.add_bar(y=["Akurasi", "Macro-F1"], x=nilai, name=nama, orientation="h", marker_color=warna, width=0.34,
                        text=[angka(v, 1) for v in nilai], textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x:.1f}<extra>" + nama + "</extra>")
        rapikan(fig, 250, "Skor 0–100, makin tinggi makin baik", barmode="group", margin=dict(l=0, r=0, t=34, b=0), xaxis=dict(range=[0, 100]),
                yaxis=dict(showgrid=False), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="reversed"))
        tampilkan(fig, "metrik_model")
        st.warning("Hasil latihan akademik, bukan prakiraan resmi. Untuk keputusan tanam atau siaga bencana, "
                   "gunakan prakiraan [BMKG](https://www.bmkg.go.id/iklim).", icon=":material/info:")
    with kanan, st.container(key="kartu_rencana", height="stretch"):
        kepala("Cara model bekerja", "Menebak sifat hujan bulan berikutnya di tiap provinsi")
        st.html('<table class="tabel lega">' + "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in (
            ("Metode", "Histogram gradient boosting"),
            ("Masukan", "Hujan 3 bulan terakhir, ONI, DMI, bulan, dan pulau"),
            ("Keluaran", "Bawah normal, normal, atau atas normal"),
            ("Data latih", f"2016–2022, {angka(model['n_latih'])} bulan-provinsi"),
            ("Data uji", "2023–2025, tidak dipakai saat melatih"))) + "</table>")

    kiri, kanan = st.columns([7, 5], gap="medium")
    with kiri, st.container(key="kartu_matriks", height="stretch"):
        matriks = json.loads(model["cm_json"])
        kepala("Di mana model salah menebak", "Matriks kebingungan data uji. Baris: kenyataan. Kolom: tebakan model. Kotak miring dari kiri atas ke kanan bawah adalah tebakan yang benar.")
        nama = ["Bawah normal", "Normal", "Atas normal"]
        persen = [[100 * v / max(sum(b), 1) for v in b] for b in matriks]
        fig = go.Figure(go.Heatmap(
            x=nama, y=nama, z=persen, text=[[f"{angka(v)}<br>{angka(p)}%" for v, p in zip(b, c)] for b, c in zip(matriks, persen)], texttemplate="%{text}",
            colorscale=[[0, "#F2F4F7"], [1, "#98A2B3"]], zmin=0, zmax=100, xgap=4, ygap=4, showscale=False, textfont=dict(size=15, color=ABU_800),
            hovertemplate="Kenyataan %{y}, ditebak %{x}: %{z:.0f}%<extra></extra>"))
        tampilkan(rapikan(fig, 360, "Tebakan model", "Kenyataan", yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(showline=False)), "matriks")
    with kanan:
        insight_model(model, dasar_model)

    with st.container(key="kartu_tebakan"):
        if tahun < 2023:
            kepala(f"Tidak ada hasil uji untuk {tahun}", "Tahun 2016–2022 dipakai untuk melatih model. Pilih 2023, 2024, atau 2025 di atas.")
            return
        uji = ambil("query_uji_model", wilayah, tahun)
        if uji.is_empty():
            kepala("Tidak ada data untuk filter ini", "Pilih pulau atau provinsi lain di samping.")
            return
        benar = uji.filter(pl.col("aktual") == pl.col("model")).height
        benar_dasar = uji.filter(pl.col("aktual") == pl.col("dasar")).height
        kepala(f"Di {tahun}, model benar {angka(100 * benar / len(uji))}%, tebakan sederhana {angka(100 * benar_dasar / len(uji))}%",
               f"Warna: tebakan model, {nama_wilayah}. Tanda × berarti kenyataannya berbeda.")
        st.html('<div class="chip-baris">' + lencana("Bawah normal", "kering") + lencana("Normal") + lencana("Atas normal", "basah") + "</div>")
        kode = {"Bawah Normal": 0, "Normal": 1, "Atas Normal": 2}
        urutan = uji["provinsi"].unique().sort().to_list()
        isi = {(b["provinsi"], b["bulan_ke"]): b for b in uji.iter_rows(named=True)}
        bulan_ada = range(1, 13)
        fig = go.Figure(go.Heatmap(
            x=BULAN, y=[singkat(p) for p in urutan], z=[[kode[isi[p, m]["model"]] if (p, m) in isi else None for m in bulan_ada] for p in urutan],
            text=[["" if (p, m) not in isi or isi[p, m]["model"] == isi[p, m]["aktual"] else "×" for m in bulan_ada] for p in urutan], texttemplate="%{text}",
            customdata=[[[isi[p, m]["model"].lower(), isi[p, m]["aktual"].lower()] if (p, m) in isi else ["", ""] for m in bulan_ada] for p in urutan],
            colorscale=[[0, "#F6A36B"], [0.33, "#F6A36B"], [0.33, "#E4E7EC"], [0.67, "#E4E7EC"], [0.67, "#84B4F6"], [1, "#84B4F6"]],
            zmin=0, zmax=2, xgap=3, ygap=3, showscale=False, textfont=dict(size=15, color=ABU_800),
            hovertemplate="%{y}, %{x}<br>Tebakan: %{customdata[0]}<br>Kenyataan: %{customdata[1]}<extra></extra>"))
        tampilkan(rapikan(fig, 90 + 25 * len(urutan), "Bulan", "Provinsi", yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(side="top", showline=False, showgrid=False)), "tebakan")


def halaman_data() -> None:
    detail = ambil("query_tabel_detail", wilayah, tahun, bulan)
    with st.container(key="kartu_data"):
        a, b = st.columns([4, 1], vertical_alignment="center")
        with a:
            kepala("Data per provinsi", f"{musim} {tahun}, {len(detail)} provinsi")
        b.download_button("Unduh CSV", detail.write_csv(), f"pantaukemarau_{tahun}.csv", "text/csv", icon=":material/download:", width="stretch")
        st.html(tabel_provinsi(detail))
    with st.container(key="kartu_sumber"):
        kepala("Sumber data dan cara membaca")
        st.markdown("""
- **Data cuaca:** Nationwide Agroclimatic Dataset for Indonesia, Mendeley Data, DOI [10.17632/3pfbdbzfff.3](https://data.mendeley.com/datasets/3pfbdbzfff), lisensi CC BY 4.0. Diolah kembali menjadi agregat bulanan. Data ini hasil model reanalisis, bukan pengukuran stasiun.
- **ONI dan DMI:** NOAA Climate Prediction Center. **Garis pantai:** Natural Earth (domain publik).
- **Rata-rata** dihitung dari 2016–2025 pada bulan yang sama. Ini bukan normal klimatologis 30 tahun.
- **Sifat hujan:** bawah normal di bawah 85%, normal 85–115%, atas normal di atas 115%.
- **Cakupan:** 612 titik di 37 provinsi. DKI Jakarta tidak tercakup. DI Yogyakarta hanya memiliki 1 titik; Bali dan Banten masing-masing 2.
- **Tampilan:** diadaptasi dari [TailAdmin](https://github.com/TailAdmin/tailadmin-free-tailwind-dashboard-template) (lisensi MIT).
""")


# --- Menu, filter, dan bilah atas ------------------------------------------------------------
HALAMAN = {
    "Ringkasan": (halaman_ringkasan, ":material/grid_view:", "Kondisi musim terpilih dalam sekali lihat"),
    "Peta": (halaman_peta, ":material/map:", "Di titik mana kekeringan terkonsentrasi"),
    "Tren dan iklim": (halaman_tren, ":material/show_chart:", "Apakah tahun ini lebih kering dari biasanya"),
    "Provinsi": (halaman_provinsi, ":material/bar_chart:", "Kapan dan di mana hujan menyimpang"),
    "Prakiraan": (halaman_prakiraan, ":material/calendar_month:", "Seberapa tepat model menebak sifat hujan bulan berikutnya"),
    "Data": (halaman_data, ":material/table_rows:", "Tabel, unduhan, dan sumber"),
}
DAFTAR_HALAMAN = [st.Page(f, title=n, icon=i, url_path=n.lower().replace(" ", "-"), default=n == "Ringkasan") for n, (f, i, _) in HALAMAN.items()]
menu = st.navigation(DAFTAR_HALAMAN)

try:
    cakupan = ambil("query_cakupan")
except (duckdb.Error, OSError):
    st.error("Data di Hugging Face belum bisa dibaca. Periksa koneksi internet, lalu muat ulang halaman.")
    st.stop()
with st.sidebar:
    st.html('<p class="label-menu">Filter</p>')
    musim = st.selectbox("Musim", list(MUSIM), help="Agustus–Oktober adalah puncak kemarau di sebagian besar Indonesia.")
    pulau = st.multiselect("Pulau", cakupan["pulau"].unique().sort().to_list(), placeholder="Semua pulau")
    pilihan = cakupan.filter(pl.col("pulau").is_in(pulau)) if pulau else cakupan
    provinsi = st.multiselect("Provinsi", pilihan["provinsi"].to_list(), placeholder="Semua provinsi")
    sembunyikan = st.toggle("Sembunyikan provinsi dengan < 5 titik", help="Rata-rata dari sedikit titik kurang mewakili provinsinya.")
    st.caption("DKI Jakarta tidak memiliki titik data, jadi tidak muncul di pilihan.")
    bergerak = st.toggle("Latar bergerak", value=True, help="Matikan kalau hujan atau debu di latar mengganggu saat membaca.")

panggung = st.container(key="panggung")  # diisi setelah data musim terpilih diketahui
with st.container(key="bilah"):
    st.html(f'<div class="remah"><span>PantauKemarau</span><i>/</i><b>{escape(menu.title)}</b><em>Data Januari 2016 – Desember 2025, 612 titik</em></div>')
    a, b = st.columns([5, 7], vertical_alignment="center", gap="medium")
    tempat_judul = a.container()
    with b.container(key="waktu"):
        tempat_pita = st.container()
        tahun = st.segmented_control("Tahun", list(range(2016, 2026)), default=2019, required=True, key="tahun",
                                     width="stretch", label_visibility="collapsed")

wilayah = (tuple(pulau), tuple(provinsi), 5 if sembunyikan else 1)
bulan = MUSIM[musim]
tren = ambil("query_tren_bulanan", wilayah)
if tren.is_empty():
    st.info("Tidak ada titik data untuk pilihan ini. Hapus salah satu provinsi, atau matikan opsi sembunyikan di menu samping.")
    st.stop()

kpi = ambil("query_kpi", wilayah, bulan)
kini = kpi.filter(pl.col("tahun") == tahun).row(0, named=True)
suasana, skala, legenda = next(isi for batas, *isi in SUASANA if kini["pct_normal"] < batas)
kuat = kekuatan(kini["pct_normal"])
st.html(gaya_adegan(suasana, bergerak, kuat))
with panggung:
    adegan()
baris_lalu = kpi.filter(pl.col("tahun") == tahun - 1)
lalu = baris_lalu.row(0, named=True) if len(baris_lalu) else None
nama_wilayah = " dan ".join(provinsi or pulau) if len(provinsi or pulau) in (1, 2) else "wilayah terpilih" if provinsi or pulau else "Indonesia"

with tempat_judul:
    enso, iod = nama_fase(kini["oni"], kini["dmi"])
    st.html(f'<h1 class="judul-halaman">{escape(menu.title)}</h1><p class="subjudul">{escape(HALAMAN[menu.title][2])}</p>'
            f'<div class="chip-baris">{lencana(nama_wilayah[0].upper() + nama_wilayah[1:])}{lencana(f"{musim} {tahun}")}'
            + lencana("ENSO netral" if enso == "Netral" else enso, {"El Niño": "kering", "La Niña": "basah"}.get(enso, ""))
            + lencana("IOD netral" if iod == "Netral" else iod, {"IOD positif": "kering", "IOD negatif": "basah"}.get(iod, "")) + "</div>")

with tempat_pita:  # 120 bulan, sejajar dengan tombol tahun di bawahnya
    pita = go.Figure(go.Heatmap(
        x=list(range(120)), y=[0], z=[tren["pct_normal"].to_list()], colorscale=SKALA, zmin=0, zmax=200, showscale=False, xgap=1.5,
        customdata=[[f"{BULAN[b.month - 1]} {b.year}" for b in tren["bulan"]]], hovertemplate="%{customdata}: %{z:.0f}% dari rata-rata<extra></extra>"))
    rapikan(pita, 40, margin=dict(l=3, r=3, t=0, b=0))
    pita.update_xaxes(visible=False, range=[-0.5, 119.5])
    pita.update_yaxes(visible=False)
    tampilkan(pita, "pita")

menu.run()

# --- Kaki halaman ------------------------------------------------------------------------------
with st.container(key="kaki"):
    a, b, c, d = st.columns([4, 3, 3, 2], gap="medium")
    a.html('<h4>PantauKemarau</h4><p>Memantau kapan dan di mana hujan di Indonesia menyimpang dari biasanya, dari 2,2 juta baris data harian. '
           'Tugas 2 Analisis Big Data 2026, kelompok Segitiga Kotak.</p>')
    b.html('<h4>Sumber data</h4><p><a href="https://data.mendeley.com/datasets/3pfbdbzfff" target="_blank">Nationwide Agroclimatic Dataset</a> (CC BY 4.0)<br>'
           '<a href="https://www.cpc.ncep.noaa.gov/" target="_blank">NOAA CPC</a>: ONI dan DMI<br>Garis pantai: Natural Earth</p>')
    c.html('<h4>Cara membaca warna</h4><div class="kunci"><i></i><p><span>Lebih kering</span><span>Rata-rata</span><span>Lebih basah</span></p></div>'
           '<p>Latar mengikuti hujan musim terpilih, dalam persen dari rata-rata 2016–2025: gurun di bawah 70, sabana 70–85, cerah 85–115, hujan 115–120, badai mulai 120. '
           'Makin jauh dari rata-rata, makin kencang geraknya. Latar hanya ilustrasi, bukan cuaca atau suhu sebenarnya.</p>')
    with d:
        st.html("<h4>Lanjut ke</h4>")
        nama = list(HALAMAN)
        for langkah in (1, 2):
            tujuan = (nama.index(menu.title) + langkah) % len(nama)
            st.page_link(DAFTAR_HALAMAN[tujuan], label=nama[tujuan], icon=HALAMAN[nama[tujuan]][1])
    st.html('<div class="tutup"><span>Bukan prakiraan resmi. Untuk keputusan lapangan, gunakan informasi BMKG.</span>'
            '<a href="https://github.com/LeiXuanz1/tugas2-abd-2026" target="_blank">Kode sumber di GitHub</a></div>')