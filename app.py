
import re
import pandas as pd
import geopandas as gpd
import folium
import streamlit as st
import plotly.express as px
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Dashboard Klasterisasi Sumatera Barat",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DATA = "data_dashboard.xlsx"
PETA = "peta_sumbar.geojson"
KOLOM_NAMA_PETA = "nama"

# ==========================================================
# WARNA TEMA DONGKER
# ==========================================================

C_DARK = "#0B1F3A"
C_MAIN = "#15365B"
C_LIGHT = "#31577D"
C_SOFT = "#E8EEF5"
C_GOLD = "#D9A441"

# Warna masing-masing klaster
WARNA = [
    "#15365B",
    "#D9A441",
    "#4F8A8B",
    "#8B78B8",
    "#D17C75",
    "#64748B",
    "#84A98C",
    "#C08457",
    "#7293B5",
    "#A3A3A3"
]

KOTA = {
    "padang", "sawahlunto", "padangpanjang",
    "bukittinggi", "payakumbuh", "pariaman"
}

TILE_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
)
TILE_ATTR = "Tiles &copy; Esri"

BERANDA = "beranda"

MENU = {
    "peta": (
        "Peta Klaster",
        "Sebaran klaster tiap wilayah pada peta interaktif."
    ),
    "profil": (
        "Profil Klaster",
        "Radar dan peta panas ciri tiap klaster."
    ),
    "pca": (
        "Visualisasi PCA",
        "Posisi wilayah pada dua komponen utama."
    ),
    "dbi": (
        "Evaluasi DBI",
        "Penentuan jumlah klaster terbaik."
    ),
    "data": (
        "Data",
        "Tabel lengkap dan unduh hasil klaster."
    ),
}

# ==========================================================
# IKON MENU
# ==========================================================

IKON = {
    "peta": (
        '<polygon points="1 6 1 22 8 18 16 22 23 18 23 2 '
        '16 6 8 2 1 6"/>'
        '<line x1="8" y1="2" x2="8" y2="18"/>'
        '<line x1="16" y1="6" x2="16" y2="22"/>'
    ),
    "profil": (
        '<line x1="18" y1="20" x2="18" y2="10"/>'
        '<line x1="12" y1="20" x2="12" y2="4"/>'
        '<line x1="6" y1="20" x2="6" y2="14"/>'
    ),
    "pca": (
        '<circle cx="6" cy="17" r="2.5"/>'
        '<circle cx="12" cy="8" r="2.5"/>'
        '<circle cx="18" cy="15" r="2.5"/>'
        '<circle cx="18" cy="5" r="1.5"/>'
    ),
    "dbi": (
        '<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/>'
        '<polyline points="17 18 23 18 23 12"/>'
    ),
    "data": (
        '<rect x="3" y="3" width="18" height="18" rx="2"/>'
        '<line x1="3" y1="9" x2="21" y2="9"/>'
        '<line x1="3" y1="15" x2="21" y2="15"/>'
        '<line x1="9" y1="3" x2="9" y2="21"/>'
    ),
}


def svg(kode, warna=C_MAIN, ukuran=28):
    return (
        f'<svg viewBox="0 0 24 24" width="{ukuran}" '
        f'height="{ukuran}" fill="none" stroke="{warna}" '
        f'stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round">{IKON[kode]}</svg>'
    )


CFG = {"displayModeBar": False}

# ==========================================================
# STYLE / CSS
# ==========================================================

st.markdown(
    """
    <style>

    html, body, [class*="css"], .stMarkdown,
    button, input {
        font-family: "Segoe UI", Inter, system-ui,
        -apple-system, sans-serif !important;
    }

    .stApp {
        background:
            radial-gradient(
                circle at 0% 0%,
                #E8EEF5 0,
                transparent 42%
            ),
            #F5F7FA;
    }

    header[data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        padding-top: 1.6rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }

    #MainMenu, footer {
        visibility: hidden;
    }

    /* SIDEBAR */

    section[data-testid="stSidebar"],
    div[data-testid="stSidebarCollapsedControl"],
    div[data-testid="collapsedControl"],
    button[data-testid="stSidebarCollapseButton"] {
        display: none !important;
    }

    /* BANNER BERANDA */

    .hero-box {
        position: relative;
        overflow: hidden;
        text-align: center;
        background: linear-gradient(
            135deg,
            #0B1F3A 0%,
            #15365B 55%,
            #31577D 100%
        );
        border-radius: 30px;
        padding: 54px 30px 46px 30px;
        margin-bottom: 36px;
        box-shadow: 0 22px 46px rgba(11,31,58,.22);
    }

    .hero-box::before {
        content: "";
        position: absolute;
        right: -80px;
        top: -100px;
        width: 340px;
        height: 340px;
        border-radius: 50%;
        background: rgba(255,255,255,.08);
    }

    .hero-box::after {
        content: "";
        position: absolute;
        left: -90px;
        bottom: -130px;
        width: 320px;
        height: 320px;
        border-radius: 50%;
        background: rgba(255,255,255,.06);
    }

    .hero-box > * {
        position: relative;
        z-index: 1;
    }

    .hero-tag {
        color: #D9A441;
        font-size: .8rem;
        font-weight: 700;
        letter-spacing: .2em;
        margin-bottom: 16px;
    }

    div.hero-box h1.hero-h {
        color: #FFFFFF !important;
        font-size: 3.3rem;
        font-weight: 800;
        line-height: 1.12;
        margin: 0 0 18px 0;
        padding: 0;
    }

    .grad {
        background: linear-gradient(
            90deg,
            #FFFFFF,
            #D9A441
        );
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        color: transparent;
    }

    .hero-p {
        color: rgba(255,255,255,.88);
        font-size: 1.05rem;
        line-height: 1.7;
        max-width: 640px;
        margin: 0 auto 30px auto;
    }

    .stats {
        display: inline-flex;
        background: rgba(255,255,255,.12);
        border: 1px solid rgba(255,255,255,.28);
        border-radius: 20px;
        backdrop-filter: blur(8px);
    }

    .stat {
        padding: 14px 36px;
        border-right: 1px solid rgba(255,255,255,.22);
    }

    .stat:last-child {
        border-right: none;
    }

    .hs-v {
        color: #FFFFFF;
        font-size: 1.9rem;
        font-weight: 700;
        line-height: 1.1;
    }

    .hs-l {
        color: rgba(255,255,255,.8);
        font-size: .78rem;
        margin-top: 2px;
    }

    .menu-t {
        text-align: center;
        color: #15365B;
        font-size: .8rem;
        font-weight: 700;
        letter-spacing: .18em;
        text-transform: uppercase;
        margin-bottom: 16px;
    }

    .foot {
        text-align: center;
        color: #94A3B8;
        font-size: .78rem;
        margin-top: 34px;
    }

    /* KARTU MENU */

    .nav-ic {
        width: 58px;
        height: 58px;
        border-radius: 18px;
        display: grid;
        place-items: center;
        margin-bottom: 14px;
        background: #E8EEF5;
    }

    .nav-t {
        color: #0B1F3A;
        font-weight: 700;
        font-size: 1.05rem;
        margin: 0;
    }

    .nav-d {
        color: #64748B;
        font-size: .82rem;
        margin: 4px 0 14px 0;
        min-height: 3.9em;
        line-height: 1.5;
    }

    div[class*="st-key-card_nav"] {
        transition: transform .18s ease,
        box-shadow .18s ease;
    }

    div[class*="st-key-card_nav"]:hover {
        transform: translateY(-5px);
        box-shadow: 0 16px 32px rgba(11,31,58,.20);
    }

    div[class*="st-key-go_"] button {
        background: linear-gradient(
            90deg,
            #0B1F3A,
            #31577D
        );
        border: none;
        box-shadow: 0 6px 14px rgba(11,31,58,.22);
    }

    div[class*="st-key-go_"] button p {
        color: #FFFFFF !important;
    }

    div[class*="st-key-go_"] button:hover {
        filter: brightness(1.12);
    }

    /* BANNER HALAMAN DETAIL */

    .ph {
        border-radius: 22px;
        padding: 22px 30px;
        margin: 8px 0 18px 0;
        background: linear-gradient(
            115deg,
            #0B1F3A,
            #15365B 60%,
            #31577D
        );
        box-shadow: 0 12px 26px rgba(11,31,58,.20);
    }

    .ph-t {
        color: #FFFFFF;
        font-size: 1.8rem;
        font-weight: 800;
        line-height: 1.2;
    }

    .ph-s {
        color: rgba(255,255,255,.88);
        font-size: .95rem;
        margin-top: 3px;
    }

    /* KARTU UMUM */

    div[class*="st-key-card_"] {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 20px !important;
        box-shadow: 0 4px 18px rgba(11,31,58,.06);
        padding: 12px 14px;
    }

    .ct {
        color: #0B1F3A;
        font-weight: 700;
        font-size: 1.02rem;
        margin: 0;
    }

    .cs {
        color: #94A3B8;
        font-size: .78rem;
        margin: 0 0 6px 0;
    }

    /* TOMBOL */

    div.stButton > button {
        border-radius: 12px;
        font-weight: 600;
        padding: .5rem 1.2rem;
    }

    div.stButton > button:hover {
        border-color: #15365B;
        color: #15365B;
    }

    /* CIRI KLASTER */

    .cr {
        border-left: 5px solid var(--acc);
        background: #F5F7FA;
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }

    .cr-h {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #0B1F3A;
        font-size: .9rem;
    }

    .cr-n {
        margin-left: auto;
        background: var(--acc);
        color: #FFFFFF;
        font-size: .7rem;
        font-weight: 700;
        padding: 1px 9px;
        border-radius: 999px;
    }

    .cr-t {
        font-size: .76rem;
        color: #475569;
        margin-top: 4px;
        line-height: 1.55;
    }

    .tag {
        display: inline-block;
        font-size: .66rem;
        font-weight: 700;
        padding: 0 6px;
        border-radius: 5px;
        margin-right: 3px;
    }

    .tag-up {
        background: #E8EEF5;
        color: #15365B;
    }

    .tag-dn {
        background: #F1F5F9;
        color: #475569;
    }

    .dot {
        width: 11px;
        height: 11px;
        border-radius: 50%;
        background: var(--acc);
        flex: none;
    }

    iframe {
        border-radius: 14px;
    }

    h2, h3, h4 {
        color: #0B1F3A;
    }

    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# PENGOLAHAN NAMA WILAYAH
# ==========================================================

def kunci(nama):
    s = re.sub(r"[^a-z ]", " ", str(nama).lower()).strip()

    awal = re.match(r"\s*(kota|kabupaten|kab)\b", s)

    eksplisit_kota = bool(awal and awal.group(1) == "kota")
    eksplisit_kab = bool(awal and awal.group(1) != "kota")

    inti = re.sub(
        r"^\s*(kota|kabupaten|kab)\b",
        "",
        s
    ).replace(" ", "")

    if eksplisit_kota:
        tipe = "kota"
    elif eksplisit_kab:
        tipe = "kab"
    else:
        tipe = "kota" if inti in KOTA else "kab"

    return f"{tipe}:{inti}"


# ==========================================================
# MEMUAT DATA
# ==========================================================

@st.cache_data
def muat_data():
    ind = pd.read_excel(
        DATA,
        sheet_name="indikator",
        index_col=0
    )

    lab = pd.read_excel(
        DATA,
        sheet_name="label_k",
        index_col=0
    )

    dbi = pd.read_excel(DATA, sheet_name="dbi")

    pca = pd.read_excel(
        DATA,
        sheet_name="pca",
        index_col=0
    )

    var = pd.read_excel(DATA, sheet_name="varians")

    return ind, lab, dbi, pca, var


@st.cache_data
def muat_peta():
    g = gpd.read_file(PETA)

    if g.crs is not None:
        g = g.to_crs(4326)

    g["kunci"] = g[KOLOM_NAMA_PETA].map(kunci)

    return g


# ==========================================================
# KOMPONEN UI
# ==========================================================

def kartu(nama):
    try:
        return st.container(
            border=True,
            key=f"card_{nama}"
        )
    except TypeError:
        return st.container(border=True)


def judul(teks, sub=""):
    st.markdown(
        f'<p class="ct">{teks}</p>'
        f'<p class="cs">{sub}</p>',
        unsafe_allow_html=True
    )


def pindah(h):
    st.session_state["halaman"] = h


def header_halaman(teks, sub):
    st.button(
        "← Menu utama",
        on_click=pindah,
        args=(BERANDA,)
    )

    st.markdown(
        f'<div class="ph">'
        f'<div class="ph-t">{teks}</div>'
        f'<div class="ph-s">{sub}</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def rapikan(fig, tinggi):
    fig.update_layout(
        template="plotly_white",
        height=tinggi,
        margin=dict(l=8, r=8, t=10, b=8),
        font=dict(
            family="Segoe UI, sans-serif",
            size=12
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.08,
            x=0.5,
            xanchor="center"
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    return fig


# ==========================================================
# MEMUAT DAN MENYIAPKAN DATA
# ==========================================================

ind, lab, dbi, pca, var = muat_data()

gdf_all = muat_peta()

k_opt = int(
    dbi.loc[dbi["DBI"].idxmin(), "K"]
)

k = k_opt

dbi_k = float(
    dbi.loc[dbi["K"] == k, "DBI"].iloc[0]
)

if "halaman" not in st.session_state:
    st.session_state["halaman"] = BERANDA

halaman = st.session_state["halaman"]

klaster = lab[f"K={k}"]

peta_warna = {
    f"Klaster {c}": WARNA[c - 1]
    for c in range(1, k + 1)
}

# ==========================================================
# PROFIL KLASTER
# ==========================================================

profil_num = ind.groupby(klaster).mean()

zc = (
    (profil_num - ind.mean())
    / ind.std().replace(0, 1)
)

ciri = {}

for c in zc.index:
    s = zc.loc[c].sort_values()

    ciri[int(c)] = (
        list(s.index[-2:][::-1]),
        list(s.index[:2])
    )

z_lab = zc.copy()

z_lab.index = [
    f"Klaster {int(i)}"
    for i in z_lab.index
]

z_lab.index.name = "Klaster"

# ==========================================================
# GABUNG DATA DENGAN PETA
# ==========================================================

nama_data = {
    kunci(n): n
    for n in klaster.index
}

gdf = gdf_all.copy()

gdf["Wilayah"] = gdf["kunci"].map(nama_data)

gdf = gdf[
    gdf["Wilayah"].notna()
].copy()

gdf["Klaster"] = (
    gdf["Wilayah"].map(klaster).astype(int)
)

hilang = sorted(
    set(klaster.index) - set(gdf["Wilayah"])
)

# ==========================================================
# PEMBUAT PETA
# ==========================================================

def tampil_peta(tinggi):
    b = gdf.total_bounds

    m = folium.Map(
        tiles=None,
        zoom_start=7,
        control_scale=True
    )

    folium.TileLayer(
        tiles=TILE_URL,
        attr=TILE_ATTR,
        name="Esri Light Gray",
        max_zoom=16
    ).add_to(m)

    folium.GeoJson(
        gdf[["Wilayah", "Klaster", "geometry"]],
        style_function=lambda f: {
            "fillColor": WARNA[
                f["properties"]["Klaster"] - 1
            ],
            "color": "#FFFFFF",
            "weight": 1.3,
            "fillOpacity": 0.9
        },
        highlight_function=lambda f: {
            "weight": 3,
            "color": C_DARK,
            "fillOpacity": 1
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["Wilayah", "Klaster"],
            aliases=["Wilayah:", "Klaster:"],
            sticky=True,
            style=(
                "background-color:white;"
                "color:#0B1F3A;"
                "font-family:sans-serif;"
                "font-size:13px;"
                "padding:8px 12px;"
                "border-radius:10px;"
                "box-shadow:0 2px 8px rgba(0,0,0,.25);"
            ),
        ),
    ).add_to(m)

    m.fit_bounds([
        [b[1], b[0]],
        [b[3], b[2]]
    ])

    legenda = (
        '<div style="position:fixed; bottom:16px; left:12px; '
        'z-index:9999; background:white; padding:10px 14px; '
        'border-radius:10px; box-shadow:0 2px 10px rgba(0,0,0,.25); '
        'font-family:Segoe UI,sans-serif; font-size:12px; '
        'line-height:1.7;"><b>Klaster</b><br>'
        +
        "".join(
            f'<span style="display:inline-block;width:12px;'
            f'height:12px;background:{WARNA[c-1]};'
            f'border-radius:3px;margin-right:7px"></span>'
            f'Klaster {c}<br>'
            for c in range(1, k + 1)
        )
        + "</div>"
    )

    m.get_root().html.add_child(
        folium.Element(legenda)
    )

    st_folium(
        m,
        height=tinggi,
        use_container_width=True,
        returned_objects=[]
    )


# ==========================================================
# GRAFIK RADAR
# ==========================================================

def fig_radar(tinggi):
    long = (
        z_lab.reset_index()
        .melt(
            id_vars="Klaster",
            var_name="Indikator",
            value_name="Skor-z"
        )
    )

    fig = px.line_polar(
        long,
        r="Skor-z",
        theta="Indikator",
        color="Klaster",
        line_close=True,
        color_discrete_map=peta_warna
    )

    fig.update_traces(
        fill="toself",
        opacity=0.5
    )

    rmin = float(long["Skor-z"].min())
    rmax = float(long["Skor-z"].max())

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                range=[rmin - 0.3, rmax + 0.3]
            )
        )
    )

    return rapikan(fig, tinggi)


# ==========================================================
# GRAFIK HEATMAP
# ==========================================================

def fig_heat(tinggi):
    skala = [
        [0, "#DCE4ED"],
        [0.5, "#F8FAFC"],
        [1, "#15365B"]
    ]

    fig = px.imshow(
        z_lab.T,
        aspect="auto",
        text_auto=".2f",
        color_continuous_scale=skala,
        color_continuous_midpoint=0,
        labels=dict(color="Skor-z")
    )

    fig.update_xaxes(side="top")

    return rapikan(fig, tinggi)


# ==========================================================
# GRAFIK PCA
# ==========================================================

def fig_pca(tinggi):
    d = pca.copy()

    d["Klaster"] = klaster.astype(str)
    d["Wilayah"] = d.index

    fig = px.scatter(
        d.sort_values("Klaster"),
        x="PC1",
        y="PC2",
        color="Klaster",
        text="Wilayah",
        hover_name="Wilayah",
        color_discrete_map={
            str(c): WARNA[c - 1]
            for c in range(1, k + 1)
        },
        labels={
            "PC1": f"PC1 ({var['PC1'].iloc[0]:.2f}%)",
            "PC2": f"PC2 ({var['PC2'].iloc[0]:.2f}%)"
        }
    )

    fig.update_traces(
        textposition="top center",
        textfont_size=10,
        marker=dict(
            size=14,
            line=dict(
                width=2,
                color="white"
            )
        )
    )

    return rapikan(fig, tinggi)


# ==========================================================
# GRAFIK DBI
# ==========================================================

def fig_dbi(tinggi):
    fig = px.area(
        dbi,
        x="K",
        y="DBI",
        markers=True
    )

    fig.update_traces(
        line=dict(
            color=C_MAIN,
            width=3
        ),
        fillcolor="rgba(21,54,91,.12)",
        marker=dict(size=8)
    )

    fig.add_scatter(
        x=[k_opt],
        y=[
            float(
                dbi.loc[
                    dbi["K"] == k_opt,
                    "DBI"
                ].iloc[0]
            )
        ],
        mode="markers",
        marker=dict(
            size=16,
            color=C_DARK,
            line=dict(
                width=2,
                color="white"
            )
        ),
        name="K optimal"
    )

    fig.update_xaxes(dtick=1)

    return rapikan(fig, tinggi)


# ==========================================================
# TABEL BERWARNA
# ==========================================================

def tabel_berwarna(data):

    def warnai(v):
        return (
            f"background-color:{WARNA[int(v)-1]};"
            "color:white;"
            "font-weight:700;"
            "text-align:center"
        )

    sty = data.style.format(precision=3)

    if hasattr(sty, "map"):
        return sty.map(
            warnai,
            subset=["Klaster"]
        )

    return sty.applymap(
        warnai,
        subset=["Klaster"]
    )


# ==========================================================
# KARTU CIRI KLASTER
# ==========================================================

def kartu_ciri():

    for c in range(1, k + 1):

        if c not in ciri:
            continue

        tinggi, rendah = ciri[c]

        n = int((klaster == c).sum())

        st.markdown(
            f"""
            <div class="cr" style="--acc:{WARNA[c-1]}">
                <div class="cr-h">
                    <span class="dot"></span>
                    <b>Klaster {c}</b>
                    <span class="cr-n">{n} wilayah</span>
                </div>

                <div class="cr-t">
                    <span class="tag tag-up">▲</span>
                    {", ".join(tinggi)}

                    &nbsp;&nbsp;

                    <span class="tag tag-dn">▼</span>
                    {", ".join(rendah)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


# ==========================================================
# PERINGATAN PETA
# ==========================================================

def peringatan_peta():

    if hilang:

        st.warning(
            "Wilayah ini belum cocok dengan file peta: "
            + ", ".join(hilang)
        )

        with st.expander(
            "Nama di file peta (untuk dicocokkan)"
        ):
            st.write(
                sorted(
                    gdf_all[KOLOM_NAMA_PETA]
                    .astype(str)
                    .unique()
                )
            )


# ==========================================================
# DATA HASIL KLASTER
# ==========================================================

out = ind.copy()

out.insert(
    0,
    "Klaster",
    klaster
)


# ==========================================================
# BERANDA / MENU UTAMA
# ==========================================================

if halaman == BERANDA:

    dbi_txt = f"{dbi_k:.4f}".replace(".", ",")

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
                Pengelompokan {len(klaster)} wilayah berdasarkan
                indikator sosial ekonomi rata-rata 2021–2025
                dengan metode K-Means.
            </div>

            <div class="stats">

                <div class="stat">
                    <div class="hs-v">{len(klaster)}</div>
                    <div class="hs-l">Wilayah</div>
                </div>

                <div class="stat">
                    <div class="hs-v">{k}</div>
                    <div class="hs-l">Klaster</div>
                </div>

                <div class="stat">
                    <div class="hs-v">{dbi_txt}</div>
                    <div class="hs-l">Nilai DBI</div>
                </div>

            </div>
        </div>

        <div class="menu-t">
            PILIH MENU
        </div>
        """,
        unsafe_allow_html=True
    )

    cols = st.columns(
        len(MENU),
        gap="medium"
    )

    for col, (kode, (nama, desk)) in zip(
        cols,
        MENU.items()
    ):

        with col:

            with kartu(f"nav_{kode}"):

                st.markdown(
                    f'<div class="nav-ic">'
                    f'{svg(kode)}</div>'
                    f'<p class="nav-t">{nama}</p>'
                    f'<p class="nav-d">{desk}</p>',
                    unsafe_allow_html=True
                )

                st.button(
                    "Buka →",
                    key=f"go_{kode}",
                    on_click=pindah,
                    args=(kode,),
                    use_container_width=True
                )

    st.markdown(
        '<div class="foot">'
        'K-Means • Evaluasi Davies-Bouldin Index'
        '</div>',
        unsafe_allow_html=True
    )


# ==========================================================
# HALAMAN PETA KLASTER
# ==========================================================

elif halaman == "peta":

    header_halaman(
        "Peta Klaster",
        f"Sebaran {len(klaster)} wilayah ke dalam {k} klaster"
    )

    peringatan_peta()

    kiri, kanan = st.columns(
        [7, 3],
        gap="large"
    )

    with kiri:

        with kartu("peta_besar"):

            tampil_peta(680)

    with kanan:

        with kartu("ciri"):

            judul(
                "Ciri Tiap Klaster",
                "▲ tertinggi dan ▼ terendah dibanding rata-rata"
            )

            kartu_ciri()

            with st.expander("Lihat anggota klaster"):

                for c in range(1, k + 1):

                    st.markdown(
                        f"**Klaster {c}**: "
                        + ", ".join(
                            klaster[
                                klaster == c
                            ].index
                        )
                    )


# ==========================================================
# HALAMAN PROFIL KLASTER
# ==========================================================

elif halaman == "profil":

    header_halaman(
        "Profil Klaster",
        "Karakteristik indikator pada tiap klaster"
    )

    a, b_ = st.columns(
        2,
        gap="large"
    )

    with a:

        with kartu("radar"):

            judul(
                "Radar",
                "Skor-z: positif = di atas rata-rata seluruh wilayah"
            )

            st.plotly_chart(
                fig_radar(440),
                use_container_width=True,
                config=CFG
            )

    with b_:

        with kartu("heat"):

            judul(
                "Peta Panas",
                "Dongker menunjukkan nilai di atas rata-rata"
            )

            st.plotly_chart(
                fig_heat(440),
                use_container_width=True,
                config=CFG
            )

    with st.expander("Lihat tabel rata-rata indikator"):

        profil = profil_num.round(4)

        profil.index = [
            f"Klaster {int(i)}"
            for i in profil.index
        ]

        profil["Jumlah wilayah"] = (
            klaster.value_counts()
            .sort_index()
            .values
        )

        st.dataframe(
            profil,
            use_container_width=True
        )


# ==========================================================
# HALAMAN VISUALISASI PCA
# ==========================================================

elif halaman == "pca":

    header_halaman(
        "Visualisasi PCA",
        f"PC1 menjelaskan {var['PC1'].iloc[0]:.2f}% "
        f"dan PC2 {var['PC2'].iloc[0]:.2f}% varians"
    )

    with kartu("pca"):

        st.plotly_chart(
            fig_pca(600),
            use_container_width=True,
            config=CFG
        )


# ==========================================================
# HALAMAN EVALUASI DBI
# ==========================================================

elif halaman == "dbi":

    header_halaman(
        "Evaluasi DBI",
        f"K optimal = {k_opt} dengan DBI terkecil "
        f"{float(dbi['DBI'].min()):.4f}".replace(".", ",")
    )

    kiri, kanan = st.columns(
        [2, 1],
        gap="large"
    )

    with kiri:

        with kartu("dbi"):

            judul(
                "Nilai DBI menurut K",
                "Titik gelap = K optimal"
            )

            st.plotly_chart(
                fig_dbi(420),
                use_container_width=True,
                config=CFG
            )

    with kanan:

        with kartu("dbi_tabel"):

            judul("Tabel DBI")

            st.dataframe(
                dbi,
                use_container_width=True,
                hide_index=True
            )


# ==========================================================
# HALAMAN DATA
# ==========================================================

else:

    header_halaman(
        "Data Hasil Klaster",
        "Nilai indikator tiap wilayah beserta klasternya"
    )

    with kartu("data"):

        pilih = st.multiselect(
            "Filter klaster",
            list(range(1, k + 1)),
            default=list(range(1, k + 1)),
            format_func=lambda c: f"Klaster {c}"
        )

        tampil = (
            out[out["Klaster"].isin(pilih)]
            .sort_values("Klaster")
        )

        st.dataframe(
            tabel_berwarna(tampil),
            use_container_width=True,
            height=520
        )

        st.download_button(
            "Unduh CSV",
            out.to_csv().encode("utf-8"),
            "hasil_klaster.csv",
            "text/csv"
        )
