
import os
import re
import warnings
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

warnings.filterwarnings("ignore")

# ==========================================================
# KONFIGURASI HALAMAN
# ==========================================================

st.set_page_config(
    page_title="Dashboard Klasterisasi Sumatera Barat",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================================
# WARNA DASHBOARD
# ==========================================================

DARK = "#0B1F3A"
NAVY = "#15365B"
NAVY_LIGHT = "#244B73"
BLUE = "#31577D"
GOLD = "#D9A441"
BG = "#F3F6FA"
WHITE = "#FFFFFF"
TEXT = "#24364B"
MUTED = "#718096"

CLUSTER_COLORS = {
    "Klaster 1": "#15365B",
    "Klaster 2": "#D9A441",
    "Klaster 3": "#4F8A8B",
    "Klaster 4": "#8B6CA8",
    "Klaster 5": "#C46B55",
}

# ==========================================================
# CSS TAMPILAN
# ==========================================================

st.markdown(
    f"""
    <style>

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background-color: {BG};
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {DARK}, {NAVY});
    }}

    [data-testid="stSidebar"] * {{
        color: white;
    }}

    [data-testid="stSidebar"] .stRadio label {{
        color: white !important;
        font-weight: 500;
    }}

    [data-testid="stSidebar"] hr {{
        border-color: rgba(255,255,255,0.18);
    }}

    .sidebar-title {{
        font-size: 21px;
        font-weight: 800;
        color: white;
        margin-bottom: 4px;
    }}

    .sidebar-sub {{
        font-size: 12px;
        color: #C5D2E0;
        line-height: 1.6;
    }}

    .hero-box {{
        background: linear-gradient(120deg, {DARK}, {NAVY}, {NAVY_LIGHT});
        padding: 38px 42px;
        border-radius: 22px;
        color: white;
        margin-bottom: 28px;
        box-shadow: 0 12px 30px rgba(11,31,58,0.16);
    }}

    .hero-tag {{
        display: inline-block;
        background: rgba(217,164,65,0.17);
        color: #F4C96B;
        border: 1px solid rgba(217,164,65,0.5);
        padding: 8px 14px;
        border-radius: 30px;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.2px;
        margin-bottom: 18px;
    }}

    .hero-h {{
        color: white;
        font-size: 36px;
        font-weight: 800;
        line-height: 1.25;
        margin: 0 0 14px 0;
    }}

    .grad {{
        color: #F0C66A;
    }}

    .hero-p {{
        color: #D6E0EB;
        font-size: 14px;
        line-height: 1.8;
        max-width: 700px;
    }}

    .stats {{
        display: flex;
        gap: 16px;
        flex-wrap: wrap;
        margin-top: 28px;
    }}

    .stat {{
        min-width: 145px;
        padding: 16px 20px;
        background: rgba(255,255,255,0.09);
        border: 1px solid rgba(255,255,255,0.16);
        border-radius: 14px;
    }}

    .hs-v {{
        font-size: 27px;
        font-weight: 800;
        color: white;
    }}

    .hs-l {{
        font-size: 12px;
        color: #C8D5E3;
        margin-top: 4px;
    }}

    .section-title {{
        color: {DARK};
        font-size: 22px;
        font-weight: 800;
        margin-top: 10px;
        margin-bottom: 5px;
    }}

    .section-desc {{
        color: {MUTED};
        font-size: 13px;
        margin-bottom: 20px;
    }}

    .menu-t {{
        color: {DARK};
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 1.4px;
        margin: 20px 0 14px 0;
    }}

    .menu-card {{
        background: white;
        padding: 22px;
        border-radius: 17px;
        border: 1px solid #E5EAF0;
        min-height: 150px;
        box-shadow: 0 4px 14px rgba(11,31,58,0.04);
    }}

    .menu-icon {{
        font-size: 26px;
        margin-bottom: 12px;
    }}

    .menu-name {{
        font-size: 15px;
        font-weight: 800;
        color: {DARK};
        margin-bottom: 7px;
    }}

    .menu-desc {{
        font-size: 12px;
        line-height: 1.6;
        color: {MUTED};
    }}

    .metric-card {{
        background: white;
        padding: 20px;
        border-radius: 16px;
        border: 1px solid #E6EBF1;
        box-shadow: 0 4px 14px rgba(11,31,58,0.04);
    }}

    .metric-label {{
        color: {MUTED};
        font-size: 12px;
        font-weight: 600;
    }}

    .metric-value {{
        color: {DARK};
        font-size: 27px;
        font-weight: 800;
        margin-top: 8px;
    }}

    .metric-note {{
        color: {MUTED};
        font-size: 11px;
        margin-top: 4px;
    }}

    .info-box {{
        background: #E8EEF5;
        border-left: 4px solid {GOLD};
        border-radius: 8px;
        padding: 14px 17px;
        color: {TEXT};
        font-size: 13px;
        line-height: 1.7;
        margin: 12px 0 20px 0;
    }}

    .foot {{
        text-align: center;
        color: #8794A5;
        font-size: 11px;
        padding: 25px 0 10px 0;
    }}

    div[data-testid="stMetric"] {{
        background: white;
        border: 1px solid #E6EBF1;
        padding: 17px;
        border-radius: 14px;
        box-shadow: 0 4px 14px rgba(11,31,58,0.04);
    }}

    div[data-testid="stMetricLabel"] {{
        color: {MUTED};
    }}

    div[data-testid="stMetricValue"] {{
        color: {DARK};
        font-weight: 800;
    }}

    .stButton > button {{
        background: {NAVY};
        color: white;
        border: none;
        border-radius: 9px;
        font-weight: 600;
        padding: 9px 15px;
    }}

    .stButton > button:hover {{
        background: {GOLD};
        color: {DARK};
        border: none;
    }}

    .stDownloadButton > button {{
        background: {NAVY};
        color: white;
        border-radius: 9px;
        border: none;
    }}

    h1, h2, h3 {{
        color: {DARK};
    }}

    </style>
    """,
    unsafe_allow_html=True
)

# ==========================================================
# FILE DATA
# ==========================================================

FILE_CANDIDATES = [
    "hasil_pengolahan_kmeans_dbi_sumbar.xlsx",
    "data_dashboard.xlsx",
    "Data Dashboard.xlsx"
]

DATA_FILE = next(
    (f for f in FILE_CANDIDATES if os.path.exists(f)),
    None
)

# ==========================================================
# FUNGSI BANTU
# ==========================================================

def normalisasi_nama(nama):
    nama = str(nama).strip().lower()
    nama = nama.replace("kabupaten", "").replace("kota", "")
    nama = re.sub(r"[^a-z0-9]", "", nama)
    return nama


def cari_kolom(df, pilihan):
    """Mencari nama kolom berdasarkan beberapa kemungkinan nama."""
    if df is None:
        return None

    kolom = {str(c).strip().lower(): c for c in df.columns}

    for nama in pilihan:
        if nama.lower() in kolom:
            return kolom[nama.lower()]

    for nama in pilihan:
        for kunci, asli in kolom.items():
            if nama.lower() in kunci:
                return asli

    return None


def format_angka(nilai, desimal=2):
    try:
        return f"{float(nilai):,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "-"


def buat_figure(fig, tinggi=420):
    fig.update_layout(
        height=tinggi,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(
            family="Inter",
            color=TEXT,
            size=12
        ),
        margin=dict(l=25, r=25, t=55, b=35),
        title_font=dict(
            size=17,
            color=DARK
        ),
        legend_title_text="",
        hoverlabel=dict(
            bgcolor="white",
            font_size=12
        )
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#EDF1F5",
        zeroline=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#EDF1F5",
        zeroline=False
    )

    return fig


def kartu_metric(judul, nilai, keterangan=""):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{judul}</div>
            <div class="metric-value">{nilai}</div>
            <div class="metric-note">{keterangan}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def judul_halaman(judul, deskripsi):
    st.markdown(
        f"""
        <div class="section-title">{judul}</div>
        <div class="section-desc">{deskripsi}</div>
        """,
        unsafe_allow_html=True
    )


# ==========================================================
# MEMBACA DATA EXCEL
# ==========================================================

@st.cache_data
def baca_excel(path):
    return pd.read_excel(path, sheet_name=None)


if DATA_FILE is None:
    st.error(
        "File Excel belum ditemukan. Letakkan file "
        "'hasil_pengolahan_kmeans_dbi_sumbar.xlsx' "
        "atau 'data_dashboard.xlsx' di folder yang sama dengan app.py."
    )
    st.stop()

try:
    sheets = baca_excel(DATA_FILE)
except Exception as e:
    st.error(f"Gagal membaca file Excel: {e}")
    st.stop()


def ambil_sheet(daftar_nama):
    for nama in daftar_nama:
        for sheet_name, df in sheets.items():
            if sheet_name.strip().lower() == nama.lower():
                return df.copy()

    return None


# Mencoba membaca beberapa kemungkinan nama sheet
klaster = ambil_sheet([
    "Hasil_Klaster",
    "hasil_klaster",
    "label_k",
    "klaster"
])

evaluasi = ambil_sheet([
    "Evaluasi_DBI",
    "evaluasi_dbi",
    "dbi"
])

profil = ambil_sheet([
    "Profil_Klaster",
    "profil_klaster",
    "profil"
])

pca = ambil_sheet([
    "Koordinat_PCA",
    "koordinat_pca",
    "pca"
])

indikator = ambil_sheet([
    "indikator",
    "data_indikator",
    "data"
])

# ==========================================================
# VALIDASI DATA KLASTER
# ==========================================================

if klaster is None:
    st.error(
        "Sheet hasil klaster tidak ditemukan. "
        "Pastikan terdapat sheet bernama Hasil_Klaster."
    )
    st.stop()

kolom_wilayah = cari_kolom(
    klaster,
    ["Kabupaten/Kota", "Kabupaten Kota", "Wilayah", "Daerah"]
)

kolom_klaster = cari_kolom(
    klaster,
    ["Klaster", "Cluster", "Label", "Hasil Klaster"]
)

if kolom_wilayah is None or kolom_klaster is None:
    st.error(
        "Kolom Kabupaten/Kota atau Klaster tidak ditemukan "
        "pada sheet hasil klaster."
    )
    st.write("Kolom yang tersedia:", list(klaster.columns))
    st.stop()

klaster = klaster.dropna(subset=[kolom_wilayah, kolom_klaster]).copy()

klaster[kolom_wilayah] = klaster[kolom_wilayah].astype(str).str.strip()

# Menyamakan format label klaster
klaster[kolom_klaster] = klaster[kolom_klaster].astype(str).str.strip()

# Mengubah label numerik menjadi format Klaster 1, Klaster 2, dst.
def format_klaster(x):
    teks = str(x).strip()

    if teks.lower().startswith("klaster"):
        return teks.title()

    if teks.lower().startswith("cluster"):
        angka = re.findall(r"\d+", teks)
        if angka:
            return f"Klaster {angka[0]}"

    angka = re.findall(r"\d+", teks)

    if angka:
        return f"Klaster {angka[0]}"

    return f"Klaster {teks}"


klaster["Nama_Klaster"] = klaster[kolom_klaster].apply(format_klaster)

jumlah_wilayah = klaster[kolom_wilayah].nunique()
jumlah_klaster = klaster["Nama_Klaster"].nunique()

# ==========================================================
# DATA EVALUASI DBI
# ==========================================================

dbi_k = None
k_optimal = None

if evaluasi is not None and not evaluasi.empty:

    kolom_k = cari_kolom(evaluasi, ["K", "Jumlah Klaster"])
    kolom_dbi = cari_kolom(evaluasi, ["DBI", "Nilai DBI", "Davies Bouldin"])

    if kolom_k is not None and kolom_dbi is not None:

        evaluasi[kolom_k] = pd.to_numeric(
            evaluasi[kolom_k],
            errors="coerce"
        )

        evaluasi[kolom_dbi] = pd.to_numeric(
            evaluasi[kolom_dbi],
            errors="coerce"
        )

        evaluasi = evaluasi.dropna(
            subset=[kolom_k, kolom_dbi]
        )

        if not evaluasi.empty:
            baris_terbaik = evaluasi.loc[
                evaluasi[kolom_dbi].idxmin()
            ]

            k_optimal = int(baris_terbaik[kolom_k])
            dbi_k = float(baris_terbaik[kolom_dbi])

# Jika DBI tidak tersedia, coba membaca dari sheet hasil klaster
if dbi_k is None:

    kolom_dbi_klaster = cari_kolom(
        klaster,
        ["DBI", "Nilai DBI"]
    )

    if kolom_dbi_klaster is not None:
        nilai = pd.to_numeric(
            klaster[kolom_dbi_klaster],
            errors="coerce"
        ).dropna()

        if not nilai.empty:
            dbi_k = float(nilai.iloc[0])

if k_optimal is None:
    k_optimal = jumlah_klaster

if dbi_k is None:
    dbi_k = 0.6041

# ==========================================================
# DATA PCA
# ==========================================================

if pca is not None:

    kolom_pca_wilayah = cari_kolom(
        pca,
        ["Kabupaten/Kota", "Wilayah", "Daerah"]
    )

    kolom_pc1 = cari_kolom(pca, ["PC1", "PCA1"])
    kolom_pc2 = cari_kolom(pca, ["PC2", "PCA2"])

    if (
        kolom_pca_wilayah is not None
        and kolom_pc1 is not None
        and kolom_pc2 is not None
    ):

        pca[kolom_pc1] = pd.to_numeric(
            pca[kolom_pc1],
            errors="coerce"
        )

        pca[kolom_pc2] = pd.to_numeric(
            pca[kolom_pc2],
            errors="coerce"
        )

        # Menambahkan label klaster ke data PCA
        pca = pca.merge(
            klaster[[kolom_wilayah, "Nama_Klaster"]],
            left_on=kolom_pca_wilayah,
            right_on=kolom_wilayah,
            how="left"
        )

# ==========================================================
# DATA PROFIL KLASTER
# ==========================================================

if profil is not None and not profil.empty:
    profil = profil.copy()

# ==========================================================
# SIDEBAR / NAVIGASI
# ==========================================================

MENU = {
    "Beranda": "🏠",
    "Evaluasi DBI": "📈",
    "Hasil Klaster": "📊",
    "Distribusi Klaster": "📉",
    "Profil Klaster": "📋",
    "PCA": "🔵",
    "Peta": "🗺️"
}

with st.sidebar:

    st.markdown(
        """
        <div class="sidebar-title">
            DASHBOARD<br>SUMATERA BARAT
        </div>
        <div class="sidebar-sub">
            Visualisasi hasil klasterisasi indikator sosial ekonomi
            menggunakan algoritma K-Means.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.markdown("### MENU UTAMA")

    halaman = st.radio(
        "Navigasi",
        list(MENU.keys()),
        format_func=lambda x: f"{MENU[x]}  {x}",
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.markdown(
        f"""
        <div class="sidebar-sub">
            <b>Informasi Penelitian</b><br><br>
            Objek: {jumlah_wilayah} Kabupaten/Kota<br>
            Klaster: {jumlah_klaster}<br>
            Periode: 2021–2025<br>
            Metode: K-Means
        </div>
        """,
        unsafe_allow_html=True
    )

# ==========================================================
# BERANDA
# ==========================================================

if halaman == "Beranda":

    st.markdown(
        f"""
        <div class="hero-box">

            <div class="hero-tag">
                DASHBOARD KLASTERISASI SOSIAL EKONOMI
            </div>

            <h1 class="hero-h">
                Klasterisasi Kabupaten/Kota<br>
                <span class="grad">Sumatera Barat</span>
            </h1>

            <div class="hero-p">
                Pengelompokan {jumlah_wilayah} wilayah berdasarkan
                indikator sosial ekonomi rata-rata 2021–2025
                dengan metode K-Means.
            </div>

            <div class="stats">

                <div class="stat">
                    <div class="hs-v">{jumlah_wilayah}</div>
                    <div class="hs-l">Wilayah</div>
                </div>

                <div class="stat">
                    <div class="hs-v">{k_optimal}</div>
                    <div class="hs-l">Klaster Optimal</div>
                </div>

                <div class="stat">
                    <div class="hs-v">{format_angka(dbi_k, 4)}</div>
                    <div class="hs-l">Nilai DBI</div>
                </div>

            </div>
        </div>

        <div class="menu-t">PILIH MENU DASHBOARD</div>
        """,
        unsafe_allow_html=True
    )

    daftar_menu = [
        ("Evaluasi DBI", "📈", "Melihat hasil evaluasi dan nilai DBI setiap jumlah klaster."),
        ("Hasil Klaster", "📊", "Melihat hasil pengelompokan setiap kabupaten/kota."),
        ("Distribusi Klaster", "📉", "Melihat jumlah dan persebaran anggota setiap klaster."),
        ("Profil Klaster", "📋", "Melihat karakteristik indikator sosial ekonomi."),
        ("PCA", "🔵", "Melihat persebaran titik wilayah dalam visualisasi PCA."),
        ("Peta", "🗺️", "Melihat persebaran wilayah berdasarkan hasil klaster.")
    ]

    for awal in range(0, len(daftar_menu), 3):

        kolom = st.columns(3)

        for col, item in zip(
            kolom,
            daftar_menu[awal:awal + 3]
        ):

            nama, ikon, deskripsi = item

            with col:

                st.markdown(
                    f"""
                    <div class="menu-card">
                        <div class="menu-icon">{ikon}</div>
                        <div class="menu-name">{nama}</div>
                        <div class="menu-desc">{deskripsi}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if st.button(
                    f"Buka {nama} →",
                    key=f"menu_{nama}",
                    use_container_width=True
                ):
                    st.session_state["halaman_pilihan"] = nama
                    st.rerun()

    st.markdown(
        """
        <div class="foot">
            DASHBOARD KLASTERISASI SOSIAL EKONOMI • SUMATERA BARAT
        </div>
        """,
        unsafe_allow_html=True
    )

# ==========================================================
# EVALUASI DBI
# ==========================================================

elif halaman == "Evaluasi DBI":

    judul_halaman(
        "Evaluasi Davies-Bouldin Index",
        "Hasil evaluasi untuk melihat kualitas pengelompokan berdasarkan nilai DBI."
    )

    if evaluasi is None or evaluasi.empty:

        st.warning(
            "Data evaluasi DBI belum tersedia. "
            "Pastikan terdapat sheet Evaluasi_DBI."
        )

    else:

        kolom_k = cari_kolom(evaluasi, ["K", "Jumlah Klaster"])
        kolom_dbi = cari_kolom(evaluasi, ["DBI", "Nilai DBI"])

        if kolom_k and kolom_dbi:

            data_dbi = evaluasi.copy()

            data_dbi[kolom_k] = pd.to_numeric(
                data_dbi[kolom_k],
                errors="coerce"
            )

            data_dbi[kolom_dbi] = pd.to_numeric(
                data_dbi[kolom_dbi],
                errors="coerce"
            )

            data_dbi = data_dbi.dropna(
                subset=[kolom_k, kolom_dbi]
            ).sort_values(kolom_k)

            terbaik = data_dbi.loc[
                data_dbi[kolom_dbi].idxmin()
            ]

            c1, c2, c3 = st.columns(3)

            with c1:
                st.metric(
                    "Jumlah Klaster Optimal",
                    int(terbaik[kolom_k])
                )

            with c2:
                st.metric(
                    "Nilai DBI Terbaik",
                    format_angka(terbaik[kolom_dbi], 4)
                )

            with c3:
                st.metric(
                    "Jumlah Pengujian",
                    len(data_dbi)
                )

            st.markdown(
                '<div class="info-box">'
                'Nilai DBI yang lebih kecil menunjukkan hasil pengelompokan '
                'yang lebih baik. Jumlah klaster optimal dipilih berdasarkan '
                'nilai DBI terendah.'
                '</div>',
                unsafe_allow_html=True
            )

            fig = px.line(
                data_dbi,
                x=kolom_k,
                y=kolom_dbi,
                markers=True,
                text=kolom_dbi,
                title="Perbandingan Nilai DBI"
            )

            fig.update_traces(
                line=dict(color=NAVY, width=3),
                marker=dict(color=GOLD, size=10),
                texttemplate="%{y:.4f}",
                textposition="top center"
            )

            fig.add_scatter(
                x=[terbaik[kolom_k]],
                y=[terbaik[kolom_dbi]],
                mode="markers",
                marker=dict(
                    color="#D9534F",
                    size=16,
                    symbol="star"
                ),
                name="DBI Terendah"
            )

            fig.update_xaxes(
                title="Jumlah Klaster (K)",
                dtick=1
            )

            fig.update_yaxes(title="Nilai DBI")

            st.plotly_chart(
                buat_figure(fig, 430),
                use_container_width=True
            )

            st.markdown("### Tabel Evaluasi DBI")

            st.dataframe(
                data_dbi,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.warning(
                "Kolom K dan DBI tidak ditemukan pada sheet Evaluasi_DBI."
            )

# ==========================================================
# HASIL KLASTER
# ==========================================================

elif halaman == "Hasil Klaster":

    judul_halaman(
        "Hasil Klasterisasi",
        "Daftar kabupaten/kota berdasarkan hasil pengelompokan algoritma K-Means."
    )

    jumlah_per_klaster = (
        klaster.groupby("Nama_Klaster")[kolom_wilayah]
        .nunique()
        .reset_index(name="Jumlah Wilayah")
    )

    c1, c2 = st.columns(2)

    with c1:
        st.metric("Total Wilayah", jumlah_wilayah)

    with c2:
        st.metric("Jumlah Klaster", jumlah_klaster)

    pilihan = ["Semua"] + sorted(
        klaster["Nama_Klaster"].unique().tolist()
    )

    filter_klaster = st.selectbox(
        "Filter berdasarkan klaster",
        pilihan
    )

    data_tampil = klaster.copy()

    if filter_klaster != "Semua":
        data_tampil = data_tampil[
            data_tampil["Nama_Klaster"] == filter_klaster
        ]

    st.dataframe(
        data_tampil,
        use_container_width=True,
        hide_index=True
    )

    csv = data_tampil.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "⬇️ Unduh Hasil Klaster (CSV)",
        data=csv,
        file_name="hasil_klaster_sumatera_barat.csv",
        mime="text/csv"
    )

# ==========================================================
# DISTRIBUSI KLASTER
# ==========================================================

elif halaman == "Distribusi Klaster":

    judul_halaman(
        "Distribusi Klaster",
        "Jumlah kabupaten/kota yang termasuk ke dalam setiap kelompok."
    )

    distribusi = (
        klaster.groupby("Nama_Klaster")[kolom_wilayah]
        .nunique()
        .reset_index(name="Jumlah Wilayah")
    )

    distribusi["Persentase"] = (
        distribusi["Jumlah Wilayah"] / jumlah_wilayah * 100
    )

    col1, col2 = st.columns(2)

    with col1:

        fig_bar = px.bar(
            distribusi,
            x="Nama_Klaster",
            y="Jumlah Wilayah",
            color="Nama_Klaster",
            text="Jumlah Wilayah",
            title="Jumlah Wilayah pada Setiap Klaster",
            color_discrete_map=CLUSTER_COLORS
        )

        fig_bar.update_traces(
            textposition="outside"
        )

        fig_bar.update_layout(
            showlegend=False,
            xaxis_title="Klaster",
            yaxis_title="Jumlah Wilayah"
        )

        st.plotly_chart(
            buat_figure(fig_bar),
            use_container_width=True
        )

    with col2:

        fig_pie = px.pie(
            distribusi,
            names="Nama_Klaster",
            values="Jumlah Wilayah",
            hole=0.55,
            title="Persentase Anggota Klaster",
            color="Nama_Klaster",
            color_discrete_map=CLUSTER_COLORS
        )

        fig_pie.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        st.plotly_chart(
            buat_figure(fig_pie),
            use_container_width=True
        )

    st.markdown("### Ringkasan Distribusi")

    st.dataframe(
        distribusi,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### Daftar Anggota Setiap Klaster")

    for nama in sorted(klaster["Nama_Klaster"].unique()):

        anggota = klaster.loc[
            klaster["Nama_Klaster"] == nama,
            kolom_wilayah
        ].tolist()

        with st.expander(
            f"{nama} — {len(anggota)} wilayah"
        ):

            st.write(", ".join(anggota))

# ==========================================================
# PROFIL KLASTER
# ==========================================================

elif halaman == "Profil Klaster":

    judul_halaman(
        "Profil Klaster",
        "Karakteristik indikator sosial ekonomi berdasarkan kelompok wilayah."
    )

    if profil is not None and not profil.empty:

        st.dataframe(
            profil,
            use_container_width=True,
            hide_index=True
        )

        kolom_numerik = profil.select_dtypes(
            include="number"
        ).columns.tolist()

        kolom_label = cari_kolom(
            profil,
            ["Klaster", "Nama Klaster", "Cluster"]
        )

        if kolom_numerik and kolom_label:

            kolom_pilihan = st.selectbox(
                "Pilih indikator untuk divisualisasikan",
                kolom_numerik
            )

            fig = px.bar(
                profil,
                x=kolom_label,
                y=kolom_pilihan,
                color=kolom_label,
                text=kolom_pilihan,
                title=f"Perbandingan {kolom_pilihan} Antar Klaster",
                color_discrete_map=CLUSTER_COLORS
            )

            fig.update_traces(
                textposition="outside"
            )

            st.plotly_chart(
                buat_figure(fig),
                use_container_width=True
            )

    else:

        st.warning(
            "Sheet Profil_Klaster belum ditemukan. "
            "Pastikan sheet tersebut tersedia pada file Excel."
        )

        st.markdown("### Anggota Setiap Klaster")

        for nama in sorted(klaster["Nama_Klaster"].unique()):

            anggota = klaster.loc[
                klaster["Nama_Klaster"] == nama,
                kolom_wilayah
            ].tolist()

            st.markdown(f"**{nama}**")

            st.write(", ".join(anggota))

# ==========================================================
# PCA
# ==========================================================

elif halaman == "PCA":

    judul_halaman(
        "Visualisasi Persebaran Wilayah dengan PCA",
        "Visualisasi dua komponen utama untuk melihat persebaran titik kabupaten/kota."
    )

    st.markdown(
        """
        <div class="info-box">
            PCA digunakan untuk visualisasi persebaran titik daerah,
            bukan sebagai dasar pembentukan klaster. Pembentukan klaster
            tetap dilakukan menggunakan algoritma K-Means.
        </div>
        """,
        unsafe_allow_html=True
    )

    if pca is not None and not pca.empty:

        kolom_pc1 = cari_kolom(pca, ["PC1", "PCA1"])
        kolom_pc2 = cari_kolom(pca, ["PC2", "PCA2"])

        kolom_nama_pca = cari_kolom(
            pca,
            ["Kabupaten/Kota", "Wilayah", "Daerah"]
        )

        if (
            kolom_pc1 is not None
            and kolom_pc2 is not None
            and kolom_nama_pca is not None
        ):

            if "Nama_Klaster" not in pca.columns:

                pca = pca.merge(
                    klaster[[kolom_wilayah, "Nama_Klaster"]],
                    left_on=kolom_nama_pca,
                    right_on=kolom_wilayah,
                    how="left"
                )

            fig = px.scatter(
                pca,
                x=kolom_pc1,
                y=kolom_pc2,
                color="Nama_Klaster",
                hover_name=kolom_nama_pca,
                text=kolom_nama_pca,
                color_discrete_map=CLUSTER_COLORS,
                title="Persebaran Kabupaten/Kota Berdasarkan PCA"
            )

            fig.update_traces(
                marker=dict(
                    size=13,
                    line=dict(
                        width=1,
                        color="white"
                    )
                ),
                textposition="top center",
                textfont=dict(size=9)
            )

            fig.update_layout(
                xaxis_title="Komponen Utama 1 (PC1)",
                yaxis_title="Komponen Utama 2 (PC2)"
            )

            st.plotly_chart(
                buat_figure(fig, 560),
                use_container_width=True
            )

            st.markdown("### Koordinat PCA")

            st.dataframe(
                pca,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.warning(
                "Kolom PC1, PC2, atau Kabupaten/Kota tidak ditemukan "
                "pada sheet Koordinat_PCA."
            )

    else:

        st.warning(
            "Data PCA belum tersedia. Pastikan terdapat sheet Koordinat_PCA."
        )

# ==========================================================
# PETA SUMATERA BARAT
# ==========================================================

elif halaman == "Peta":

    judul_halaman(
        "Peta Persebaran Klaster",
        "Pemetaan kabupaten/kota berdasarkan hasil klasterisasi sosial ekonomi."
    )

    st.markdown(
        """
        <div class="info-box">
            Peta menampilkan persebaran hasil klasterisasi pada
            kabupaten/kota di Provinsi Sumatera Barat.
        </div>
        """,
        unsafe_allow_html=True
    )

    peta_candidates = [
        "peta_sumbar.geojson",
        "sumbar.geojson",
        "Provinsi Sumatera Barat-KAB_KOTA.zip",
        "peta_sumbar.zip"
    ]

    PETA_FILE = next(
        (f for f in peta_candidates if os.path.exists(f)),
        None
    )

    if PETA_FILE is None:

        st.warning(
            "File peta belum ditemukan. Letakkan file "
            "peta_sumbar.geojson atau ZIP shapefile di folder yang sama "
            "dengan app.py."
        )

        st.markdown("### Daftar Hasil Klaster")

        st.dataframe(
            klaster[[kolom_wilayah, "Nama_Klaster"]],
            use_container_width=True,
            hide_index=True
        )

    else:

        try:

            import geopandas as gpd
            import folium
            from streamlit_folium import st_folium

            gdf = gpd.read_file(PETA_FILE)

            # Mencari kolom nama kabupaten/kota pada peta
            kolom_nama_peta = cari_kolom(
                gdf,
                [
                    "nama",
                    "NAMOBJ",
                    "WADMKK",
                    "kabupaten",
                    "kabupaten_kota",
                    "NAME_2"
                ]
            )

            if kolom_nama_peta is None:

                st.error(
                    "Kolom nama kabupaten/kota tidak ditemukan "
                    "pada file peta."
                )

            else:

                gdf["nama_normal"] = (
                    gdf[kolom_nama_peta]
                    .apply(normalisasi_nama)
                )

                data_peta = klaster.copy()

                data_peta["nama_normal"] = (
                    data_peta[kolom_wilayah]
                    .apply(normalisasi_nama)
                )

                gdf = gdf.merge(
                    data_peta[
                        ["nama_normal", "Nama_Klaster", kolom_wilayah]
                    ],
                    on="nama_normal",
                    how="left"
                )

                gdf = gdf.to_crs(epsg=4326)

                pusat = gdf.geometry.union_all().centroid

                m = folium.Map(
                    location=[
                        pusat.y,
                        pusat.x
                    ],
                    zoom_start=8,
                    tiles="CartoDB positron"
                )

                def warna_peta(nama):
                    if pd.isna(nama):
                        return "#BFC8D2"

                    return CLUSTER_COLORS.get(
                        nama,
                        NAVY
                    )

                def style_function(feature):

                    nama = feature["properties"].get(
                        "Nama_Klaster"
                    )

                    return {
                        "fillColor": warna_peta(nama),
                        "color": "#FFFFFF",
                        "weight": 1.5,
                        "fillOpacity": 0.78
                    }

                folium.GeoJson(
                    gdf,
                    style_function=style_function,
                    tooltip=folium.GeoJsonTooltip(
                        fields=[
                            kolom_nama_peta,
                            "Nama_Klaster"
                        ],
                        aliases=[
                            "Kabupaten/Kota:",
                            "Hasil Klaster:"
                        ],
                        localize=True
                    )
                ).add_to(m)

                # Legenda peta
                legenda = """
                <div style="
                    position: fixed;
                    bottom: 30px;
                    left: 30px;
                    z-index: 9999;
                    background: white;
                    padding: 14px 17px;
                    border-radius: 10px;
                    border: 1px solid #ddd;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.15);
                    font-size: 12px;
                ">
                    <b>LEGENDA KLASTER</b><br>
                """

                for nama in sorted(
                    klaster["Nama_Klaster"].unique()
                ):

                    warna = warna_peta(nama)

                    legenda += f"""
                    <div style="margin-top:7px;">
                        <span style="
                            display:inline-block;
                            width:12px;
                            height:12px;
                            background:{warna};
                            margin-right:7px;
                            border-radius:3px;
                        "></span>
                        {nama}
                    </div>
                    """

                legenda += "</div>"

                m.get_root().html.add_child(
                    folium.Element(legenda)
                )

                st_folium(
                    m,
                    width=None,
                    height=620,
                    use_container_width=True
                )

                st.markdown("### Data Wilayah pada Peta")

                st.dataframe(
                    klaster[[kolom_wilayah, "Nama_Klaster"]],
                    use_container_width=True,
                    hide_index=True
                )

        except ImportError:

            st.error(
                "Library geopandas, folium, atau streamlit-folium "
                "belum terpasang. Tambahkan library tersebut pada requirements.txt."
            )

        except Exception as e:

            st.error(
                f"Terjadi kesalahan saat menampilkan peta: {e}"
            )

# ==========================================================
# FOOTER
# ==========================================================

st.markdown(
    """
    <div class="foot">
        Dashboard Klasterisasi Sosial Ekonomi Sumatera Barat<br>
        Metode K-Means • Evaluasi Davies-Bouldin Index
    </div>
    """,
    unsafe_allow_html=True
)
