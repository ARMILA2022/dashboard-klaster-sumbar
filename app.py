import re
import pandas as pd
import geopandas as gpd
import folium
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from streamlit_folium import st_folium

LABEL_DASHBOARD = "Dashboard Interaktif Sumbar 2021–2025"

st.set_page_config(
    page_title="Klasterisasi Sosial Ekonomi Sumbar 2021–2025",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DATA = "data_dashboard.xlsx"
PETA = "peta_sumbar.geojson"
KOLOM_NAMA_PETA = "nama"

# Warna klaster (harus berbeda satu sama lain agar peta terbaca):
# marun, emas, hijau tosca, biru baja, oranye bata, ungu, abu, hijau zaitun, mawar, hitam
WARNA = ["#8C1D2F", "#E0A93B", "#0F766E", "#3B6FB6", "#C2410C",
         "#7C5CBF", "#64748B", "#84A52C", "#D6527A", "#1C1A1D"]
KOTA = {"padang", "sawahlunto", "padangpanjang", "bukittinggi", "payakumbuh", "pariaman"}

# Basemap gratis tanpa API key
TILE_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
            "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
TILE_ATTR = "Tiles &copy; Esri"

# Tema: marun (utama) + emas (aksen), terinspirasi songket Minang
C_DARK = "#5E1220"
C_MAIN = "#8C1D2F"
C_LIGHT = "#A8283D"
C_SOFT = "#F7E6E9"
C_GOLD = "#E0A93B"
C_INK = "#1C1A1D"

BERANDA = "beranda"
# kode halaman: (judul, deskripsi)
MENU = {
    "peta": ("Peta Klaster", "Sebaran klaster tiap wilayah pada peta interaktif."),
    "profil": ("Profil Klaster", "Ciri dan kondisi indikator tiap klaster."),
    "pca": ("Visualisasi PCA", "Posisi wilayah pada dua komponen utama."),
    "dbi": ("Evaluasi DBI", "Penentuan jumlah klaster terbaik."),
    "data": ("Data", "Tabel lengkap dan unduh hasil klaster."),
}

# Ikon garis satu warna (SVG)
IKON = {
    "peta": '<polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"/>'
            '<line x1="8" y1="2" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="22"/>',
    "profil": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/>'
              '<line x1="6" y1="20" x2="6" y2="14"/>',
    "pca": '<circle cx="6" cy="17" r="2.5"/><circle cx="12" cy="8" r="2.5"/>'
           '<circle cx="18" cy="15" r="2.5"/><circle cx="18" cy="5" r="1.5"/>',
    "dbi": '<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/>'
           '<polyline points="17 18 23 18 23 12"/>',
    "data": '<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/>'
            '<line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/>',
}


def svg(kode, warna=C_MAIN, ukuran=28):
    return (f'<svg viewBox="0 0 24 24" width="{ukuran}" height="{ukuran}" fill="none" '
            f'stroke="{warna}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{IKON[kode]}</svg>')


CFG = {"displayModeBar": False}   # sembunyikan toolbar Plotly

# ================================================================== STYLE
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stMarkdown, button, input {
        font-family: "Plus Jakarta Sans", "Segoe UI", system-ui, sans-serif !important;
    }
    .stApp {
        background:
            repeating-linear-gradient(45deg,  rgba(140,29,47,.035) 0 1px, transparent 1px 46px),
            repeating-linear-gradient(-45deg, rgba(140,29,47,.035) 0 1px, transparent 1px 46px),
            radial-gradient(circle at 0% 0%, rgba(140,29,47,.08) 0, transparent 42%),
            radial-gradient(circle at 100% 100%, rgba(224,169,59,.10) 0, transparent 40%),
            linear-gradient(180deg, #F8F2F3 0%, #EFF1F5 100%);
        background-attachment: fixed;
    }
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px;}
    #MainMenu, footer {visibility: hidden;}

    /* Sidebar tidak dipakai */
    section[data-testid="stSidebar"],
    div[data-testid="stSidebarCollapsedControl"],
    div[data-testid="collapsedControl"],
    button[data-testid="stSidebarCollapseButton"] {display: none !important;}

    /* ---------- Banner Beranda ---------- */
    .hero-box {
        position:relative; overflow:hidden; text-align:left;
        background: linear-gradient(135deg, #5E1220 0%, #8C1D2F 70%);
        border-radius:24px; padding:48px 48px 40px 48px; margin-bottom:36px;
        box-shadow:0 22px 46px rgba(94,18,32,.28);
    }
    /* pola belah ketupat tipis ala songket di sisi kanan */
    .hero-box::before {
        content:""; position:absolute; inset:0 0 0 52%;
        background:
            repeating-linear-gradient(45deg,  rgba(224,169,59,.24) 0 2px, transparent 2px 28px),
            repeating-linear-gradient(-45deg, rgba(224,169,59,.24) 0 2px, transparent 2px 28px);
        -webkit-mask-image: linear-gradient(90deg, transparent, #000 65%);
                mask-image: linear-gradient(90deg, transparent, #000 65%);
        pointer-events:none;
    }
    .hero-box > * {position:relative; z-index:1;}
    .hero-tag {display:inline-block; color:#FBE3A8; font-size:.88rem; font-weight:600;
        padding:6px 16px; border-radius:999px; margin-bottom:18px;
        background:rgba(224,169,59,.16); border:1px solid rgba(224,169,59,.55);}
    div.hero-box h1.hero-h {
        font-family:"Bricolage Grotesque", sans-serif !important;
        color:#FFFFFF !important; font-size:3.3rem; font-weight:800;
        line-height:1.08; letter-spacing:-.02em; margin:0 0 16px 0; padding:0;}
    .hero-p {color:#F4DDE0; font-size:1.05rem; line-height:1.7;
        max-width:560px; margin:0 0 30px 0;}
    .stats {display:flex; gap:44px; flex-wrap:wrap;}
    .stat {padding:0;}
    .hs-v {font-family:"Bricolage Grotesque", sans-serif; color:#E0A93B;
        font-size:2.3rem; font-weight:800; line-height:1.05;}
    .hs-l {color:#F4DDE0; font-size:.85rem; margin-top:4px;}

    .menu-t {font-family:"Bricolage Grotesque", sans-serif; color:#1C1A1D;
        font-size:1.35rem; font-weight:600; margin-bottom:14px;}
    .foot {text-align:center; color:#94A3B8; font-size:.78rem; margin-top:34px;}

    /* ---------- Kartu menu ---------- */
    .nav-ic {width:50px; height:50px; border-radius:12px; display:grid; place-items:center;
        margin-bottom:14px; background:#F7E6E9;}
    .nav-t {color:#1C1A1D; font-weight:700; font-size:1.05rem; margin:0;}
    .nav-d {color:#5C5A60; font-size:.84rem; margin:4px 0 14px 0; min-height:3.9em; line-height:1.5;}
    div[class*="st-key-card_nav"] {transition: border-color .15s ease, box-shadow .15s ease;}
    div[class*="st-key-card_nav"]:hover {
        border-color:#8C1D2F !important; box-shadow:0 10px 24px rgba(140,29,47,.16);
    }
    div[class*="st-key-go_"] button {
        background:#8C1D2F; border:none; box-shadow:none;
    }
    div[class*="st-key-go_"] button p {color:#FFFFFF !important;}
    div[class*="st-key-go_"] button:hover {background:#5E1220;}
    div[class*="st-key-go_"] button:focus-visible {outline:3px solid #E0A93B; outline-offset:2px;}

    /* ---------- Banner halaman detail ---------- */
    .ph {position:relative; overflow:hidden; border-radius:18px; padding:22px 30px; margin:8px 0 18px 0;
        background: linear-gradient(115deg, #5E1220, #8C1D2F);
        border-bottom:4px solid #E0A93B;
        box-shadow:0 12px 26px rgba(94,18,32,.22);}
    .ph-t {font-family:"Bricolage Grotesque", sans-serif; color:#FFFFFF;
        font-size:1.8rem; font-weight:800; line-height:1.2;}
    .ph-s {color:#F4DDE0; font-size:.95rem; margin-top:3px;}

    /* ---------- Kartu umum ---------- */
    div[class*="st-key-card_"] {
        background:#fff !important; border:1px solid #E3E5EB !important;
        border-radius:14px !important; box-shadow:0 2px 10px rgba(28,26,29,.05);
        padding:12px 14px;
    }
    .ct {color:#1C1A1D; font-weight:700; font-size:1.02rem; margin:0;}
    .cs {color:#7A7880; font-size:.78rem; margin:0 0 6px 0;}

    /* ---------- Tombol ---------- */
    div.stButton > button {border-radius:10px; font-weight:600; padding:.5rem 1.2rem;}
    div.stButton > button:hover {border-color:#8C1D2F; color:#8C1D2F;}

    /* ---------- Ciri klaster ---------- */
    .cr {border-left:5px solid var(--acc); background:#F8F8FA; border-radius:10px;
        padding:10px 14px; margin-bottom:10px;}
    .cr-h {display:flex; align-items:center; gap:8px; color:#1C1A1D; font-size:.9rem;}
    .cr-n {margin-left:auto; background:var(--acc); color:#fff; font-size:.7rem;
        font-weight:700; padding:1px 9px; border-radius:999px;}
    .cr-t {font-size:.76rem; color:#475569; margin-top:4px; line-height:1.55;}
    .tag {display:inline-block; font-size:.66rem; font-weight:700; padding:0 6px;
        border-radius:5px; margin-right:3px;}
    .tag-up {background:#F7E6E9; color:#5E1220;}
    .tag-dn {background:#ECEDF1; color:#475569;}
    .dot {width:11px; height:11px; border-radius:50%; background:var(--acc); flex:none;}

    /* ---------- Halaman Profil ---------- */
    .how {background:#FFF8E8; border:1px solid #F1DFAE; border-left:5px solid #E0A93B;
        border-radius:10px; padding:12px 16px; margin-bottom:16px;
        font-size:.88rem; line-height:1.6; color:#3B3320;}
    .pk-grid {display:grid; grid-template-columns:repeat(var(--n), 1fr); gap:16px;
        align-items:stretch;}
    @media (max-width:900px) {.pk-grid {grid-template-columns:1fr;}}
    .pk {background:#fff; border:1px solid #E3E5EB; border-top:5px solid var(--acc);
        border-radius:14px; padding:14px 16px;
        box-shadow:0 2px 10px rgba(28,26,29,.05);}
    .pk-h {display:flex; align-items:center; gap:8px; color:#5C5A60;
        font-size:.82rem; font-weight:600;}
    .pk-n {font-family:"Bricolage Grotesque", sans-serif; font-size:1.5rem;
        font-weight:800; color:#1C1A1D; line-height:1.15; margin:4px 0 2px 0;}
    .pk-m {font-size:.8rem; color:#7A7880; margin-bottom:10px;}
    .pk-r {font-size:.82rem; color:#1C1A1D; line-height:1.5; margin-top:6px;}
    .pk-r span {display:block; font-size:.72rem; font-weight:700; color:#7A7880;}
    .pk-a {font-size:.74rem; color:#7A7880; margin-top:10px; line-height:1.5;
        border-top:1px dashed #E3E5EB; padding-top:8px;}

    .pk-top {display:flex; align-items:baseline; gap:8px; margin:8px 0 14px 0;}
    .pk-big {font-family:"Bricolage Grotesque", sans-serif; font-size:2.6rem;
        font-weight:800; color:var(--acc); line-height:1;}
    .pk-top .pk-m {margin:0; font-size:.9rem;}
    .pk-k {font-size:.78rem; color:#5C5A60; font-weight:600;}
    .meter {position:relative; height:9px; border-radius:99px; background:#ECEDF1;
        margin:8px 0 4px 0;}
    .meter::before {content:""; position:absolute; left:50%; top:-3px; width:2px;
        height:15px; background:#9A98A0; z-index:2;}
    .meter-f {position:absolute; top:0; height:100%; background:var(--acc); border-radius:99px;}
    .meter-l {display:flex; justify-content:space-between; font-size:.66rem;
        color:#8A8890; margin-bottom:12px;}
    .chip {display:inline-block; font-size:.72rem; padding:2px 9px; margin:0 4px 5px 0;
        border-radius:999px; background:#F3F4F7; color:#3B3A3F;}
    .pk-a {border-top:none !important; padding-top:10px !important;}
    /* ---------- Sekilas temuan (beranda) ---------- */
    .ins-grid {display:grid; grid-template-columns:repeat(3, 1fr); gap:16px;
        margin:0 0 30px 0;}
    @media (max-width:900px) {.ins-grid {grid-template-columns:1fr;}}
    .ins {background:#fff; border:1px solid #E3E5EB; border-left:5px solid var(--acc);
        border-radius:12px; padding:14px 18px;}
    .ins-k {font-size:.78rem; color:#7A7880; font-weight:600;}
    .ins-v {font-family:"Bricolage Grotesque", sans-serif; font-size:1.35rem;
        font-weight:800; color:#1C1A1D; margin:2px 0 4px 0;}
    .ins-d {font-size:.82rem; color:#5C5A60; line-height:1.5;}

    iframe {border-radius:12px;}
    h2, h3, h4 {color:#1C1A1D;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ================================================================== DATA
def kunci(nama):
    """Samakan penulisan nama wilayah antara data dan peta."""
    s = re.sub(r"[^a-z ]", " ", str(nama).lower()).strip()
    awal = re.match(r"\s*(kota|kabupaten|kab)\b", s)
    eksplisit_kota = bool(awal and awal.group(1) == "kota")
    eksplisit_kab = bool(awal and awal.group(1) != "kota")
    inti = re.sub(r"^\s*(kota|kabupaten|kab)\b", "", s).replace(" ", "")
    if eksplisit_kota:
        tipe = "kota"
    elif eksplisit_kab:
        tipe = "kab"
    else:
        tipe = "kota" if inti in KOTA else "kab"
    return f"{tipe}:{inti}"


@st.cache_data
def muat_data():
    ind = pd.read_excel(DATA, sheet_name="indikator", index_col=0)
    lab = pd.read_excel(DATA, sheet_name="label_k", index_col=0)
    dbi = pd.read_excel(DATA, sheet_name="dbi")
    pca = pd.read_excel(DATA, sheet_name="pca", index_col=0)
    var = pd.read_excel(DATA, sheet_name="varians")
    return ind, lab, dbi, pca, var


@st.cache_data
def muat_peta():
    g = gpd.read_file(PETA)
    if g.crs is not None:
        g = g.to_crs(4326)
    g["kunci"] = g[KOLOM_NAMA_PETA].map(kunci)
    return g


# ================================================================== KOMPONEN UI
def kartu(nama):
    """Kartu putih berbingkai; key dipakai CSS (fallback ke bingkai bawaan)."""
    try:
        return st.container(border=True, key=f"card_{nama}")
    except TypeError:
        return st.container(border=True)


def judul(teks, sub=""):
    st.markdown(f'<p class="ct">{teks}</p><p class="cs">{sub}</p>', unsafe_allow_html=True)


def pindah(h):
    st.session_state["halaman"] = h


def header_halaman(teks, sub):
    st.button("← Menu utama", on_click=pindah, args=(BERANDA,))
    st.markdown(f'<div class="ph"><div class="ph-t">{teks}</div>'
                f'<div class="ph-s">{sub}</div></div>', unsafe_allow_html=True)


def rapikan(fig, tinggi):
    fig.update_layout(
        template="plotly_white", height=tinggi,
        margin=dict(l=8, r=8, t=10, b=8),
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=12),
        legend=dict(orientation="h", yanchor="top", y=-0.08, x=0.5, xanchor="center"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ================================================================== MUAT DATA
ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])
k = k_opt                                   # jumlah klaster otomatis = K optimal
dbi_k = float(dbi.loc[dbi["K"] == k, "DBI"].iloc[0])

if "halaman" not in st.session_state:
    st.session_state["halaman"] = BERANDA
halaman = st.session_state["halaman"]

klaster = lab[f"K={k}"]

# ================================================================== OLAH PROFIL
profil_num = ind.groupby(klaster).mean()
zc = (profil_num - ind.mean()) / ind.std().replace(0, 1)       # skor-z per klaster
ciri = {}
for c in zc.index:
    s = zc.loc[c].sort_values()
    ciri[int(c)] = (list(s.index[-2:][::-1]), list(s.index[:2]))

# ---- skor kondisi: positif = lebih baik (indikator "buruk" dibalik tandanya) ----
INDIKATOR = {
    "Kemiskinan": "Kemiskinan", "PDRB": "PDRB", "TPT": "Pengangguran (TPT)",
    "Gini": "Ketimpangan (Gini)", "UHH": "Umur Harapan Hidup",
    "HLS": "Harapan Lama Sekolah", "RLS": "Rata-rata Lama Sekolah",
    "Pengeluaran": "Pengeluaran per Kapita", "Laju": "Laju Pertumbuhan",
}
BURUK = {"Kemiskinan", "TPT", "Gini"}          # makin tinggi makin tidak baik


def label_ind(x):
    return INDIKATOR.get(x, x)


gz = zc * pd.Series({c: (-1 if c in BURUK else 1) for c in zc.columns})
urut = list(gz.mean(axis=1).sort_values(ascending=False).index)   # terbaik -> terendah
nama_klaster = {}
for i, c in enumerate(urut):
    if i == 0:
        nama_klaster[int(c)] = "Tinggi"
    elif i == len(urut) - 1:
        nama_klaster[int(c)] = "Rendah"
    else:
        nama_klaster[int(c)] = "Menengah" if len(urut) == 3 else f"Menengah {i}"
label_k = {c: f"Klaster {c} · {nama_klaster[c]}" for c in nama_klaster}
peta_warna = {label_k[c]: WARNA[c - 1] for c in label_k}


def ringkas(c):
    s = gz.loc[c].sort_values()
    unggul = [label_ind(i) for i in s.index[::-1][:2] if s[i] >= 0.5]
    lemah = [label_ind(i) for i in s.index[:2] if s[i] <= -0.5]
    return unggul, lemah

# ---- gabungkan peta dengan hasil klaster ----
nama_data = {kunci(n): n for n in klaster.index}
gdf = gdf_all.copy()
gdf["Wilayah"] = gdf["kunci"].map(nama_data)
gdf = gdf[gdf["Wilayah"].notna()].copy()
gdf["Klaster"] = gdf["Wilayah"].map(klaster).astype(int)

hilang = sorted(set(klaster.index) - set(gdf["Wilayah"]))


# ================================================================== BUILDER GRAFIK
def tampil_peta(tinggi):
    b = gdf.total_bounds
    m = folium.Map(tiles=None, zoom_start=7, control_scale=True)
    folium.TileLayer(tiles=TILE_URL, attr=TILE_ATTR, name="Esri Light Gray",
                     max_zoom=16).add_to(m)
    folium.GeoJson(
        gdf[["Wilayah", "Klaster", "geometry"]],
        style_function=lambda f: {
            "fillColor": WARNA[f["properties"]["Klaster"] - 1],
            "color": "#FFFFFF", "weight": 1.3, "fillOpacity": 0.9},
        highlight_function=lambda f: {"weight": 3, "color": C_INK, "fillOpacity": 1},
        tooltip=folium.GeoJsonTooltip(
            fields=["Wilayah", "Klaster"], aliases=["Wilayah:", "Klaster:"], sticky=True,
            style=("background-color:white; color:#1C1A1D; font-family:sans-serif; "
                   "font-size:13px; padding:8px 12px; border-radius:10px; "
                   "box-shadow:0 2px 8px rgba(0,0,0,.25);")),
    ).add_to(m)
    m.fit_bounds([[b[1], b[0]], [b[3], b[2]]])
    legenda = (
        '<div style="position:fixed; bottom:16px; left:12px; z-index:9999; '
        'background:white; padding:10px 14px; border-radius:10px; '
        'box-shadow:0 2px 10px rgba(0,0,0,.25); font-family:Segoe UI,sans-serif; '
        'font-size:12px; line-height:1.7;"><b>Klaster</b><br>'
        + "".join(
            f'<span style="display:inline-block;width:12px;height:12px;'
            f'background:{WARNA[c-1]};border-radius:3px;margin-right:7px"></span>'
            f'{label_k[c]}<br>' for c in range(1, k + 1))
        + "</div>")
    m.get_root().html.add_child(folium.Element(legenda))
    st_folium(m, height=tinggi, use_container_width=True, returned_objects=[])


def fig_titik(tinggi):
    """Satu baris per indikator; titik berwarna = klaster. Kanan = lebih baik."""
    m = max(abs(float(gz.values.min())), abs(float(gz.values.max()))) + 0.4
    inds = [label_ind(x) for x in gz.columns]
    gx, gy = [], []
    for col, nm in zip(gz.columns, inds):
        gx += [float(gz[col].min()), float(gz[col].max()), None]
        gy += [nm, nm, None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=gx, y=gy, mode="lines", hoverinfo="skip",
                             showlegend=False, line=dict(color="#D5D7DE", width=4)))
    for c in gz.index:
        c = int(c)
        fig.add_trace(go.Scatter(
            x=gz.loc[c].values, y=inds, mode="markers", name=label_k[c],
            marker=dict(size=18, color=WARNA[c - 1], line=dict(width=2.5, color="white")),
            customdata=profil_num.loc[c].values,
            hovertemplate="%{y}<br>" + label_k[c] + "<br>Rata-rata: %{customdata:.2f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color="#9A98A0", width=1.5, dash="dot"))
    fig.update_xaxes(range=[-m, m], showticklabels=False, zeroline=False, showgrid=False)
    fig.update_yaxes(autorange="reversed", gridcolor="#EEF0F4", tickfont=dict(size=13))
    for x, t, anc in [(-m, "◀ lebih buruk dari rata-rata", "left"),
                      (0, "rata-rata", "center"),
                      (m, "lebih baik dari rata-rata ▶", "right")]:
        fig.add_annotation(x=x, y=1.06, xref="x", yref="paper", text=t, showarrow=False,
                           xanchor=anc, font=dict(size=12, color="#5C5A60"))
    fig = rapikan(fig, tinggi)
    fig.update_layout(margin=dict(l=8, r=8, t=50, b=8), hovermode="closest")
    return fig


def fig_pca(tinggi):
    d = pca.copy()
    d["Klaster"] = klaster.astype(str)
    d["Wilayah"] = d.index
    fig = px.scatter(
        d.sort_values("Klaster"), x="PC1", y="PC2", color="Klaster",
        text="Wilayah", hover_name="Wilayah",
        color_discrete_map={str(c): WARNA[c - 1] for c in range(1, k + 1)},
        labels={"PC1": f"PC1 ({var['PC1'].iloc[0]:.2f}%)",
                "PC2": f"PC2 ({var['PC2'].iloc[0]:.2f}%)"})
    fig.update_traces(textposition="top center", textfont_size=10,
                      marker=dict(size=14, line=dict(width=2, color="white")))
    return rapikan(fig, tinggi)


def fig_dbi(tinggi):
    fig = px.area(dbi, x="K", y="DBI", markers=True)
    fig.update_traces(line=dict(color=C_MAIN, width=3),
                      fillcolor="rgba(140,29,47,.12)", marker=dict(size=8))
    fig.add_scatter(
        x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
        mode="markers", marker=dict(size=16, color=C_GOLD,
                                    line=dict(width=2, color=C_DARK)),
        name="K optimal")
    fig.update_xaxes(dtick=1)
    return rapikan(fig, tinggi)


def tabel_berwarna(data):
    def warnai(v):
        return (f"background-color:{WARNA[int(v) - 1]}; color:white; "
                "font-weight:700; text-align:center")
    sty = data.style.format(precision=3)
    if hasattr(sty, "map"):
        return sty.map(warnai, subset=["Klaster"])
    return sty.applymap(warnai, subset=["Klaster"])


def kartu_ciri():
    for c in range(1, k + 1):
        if c not in ciri:
            continue
        tinggi, rendah = ciri[c]
        n = int((klaster == c).sum())
        st.markdown(
            f"""
            <div class="cr" style="--acc:{WARNA[c-1]}">
                <div class="cr-h"><span class="dot"></span><b>Klaster {c} · {nama_klaster[c]}</b>
                    <span class="cr-n">{n} wilayah</span></div>
                <div class="cr-t"><span class="tag tag-up">▲</span>{", ".join(tinggi)}
                    &nbsp;&nbsp;<span class="tag tag-dn">▼</span>{", ".join(rendah)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def peringatan_peta():
    if hilang:
        st.warning("Wilayah ini belum cocok dengan file peta: " + ", ".join(hilang))
        with st.expander("Nama di file peta (untuk dicocokkan)"):
            st.write(sorted(gdf_all[KOLOM_NAMA_PETA].astype(str).unique()))


out = ind.copy()
out.insert(0, "Klaster", klaster)

# ================================================================== BERANDA (MENU UTAMA)
if halaman == BERANDA:
    dbi_txt = f"{dbi_k:.4f}".replace(".", ",")

    def nama_singkat(c):
        n_ = list(klaster[klaster == c].index)
        teks = ", ".join(n_[:3])
        return teks + (f" dan {len(n_) - 3} lainnya" if len(n_) > 3 else "")

    c_atas, c_bawah = int(urut[0]), int(urut[-1])
    c_besar = int(klaster.value_counts().idxmax())
    n_besar = int((klaster == c_besar).sum())
    kotak = [
        (c_atas, f"Klaster {nama_klaster[c_atas]}",
         f"{int((klaster == c_atas).sum())} wilayah", nama_singkat(c_atas)),
        (c_besar, "Kelompok terbesar", f"Klaster {nama_klaster[c_besar]}",
         f"{n_besar} dari {len(klaster)} wilayah ({n_besar / len(klaster) * 100:.0f}%)"),
        (c_bawah, f"Klaster {nama_klaster[c_bawah]}",
         f"{int((klaster == c_bawah).sum())} wilayah", nama_singkat(c_bawah)),
    ]
    insight_html = '<div class="ins-grid">' + "".join(
        f'<div class="ins" style="--acc:{WARNA[c - 1]}"><div class="ins-k">{a}</div>'
        f'<div class="ins-v">{b}</div><div class="ins-d">{d}</div></div>'
        for c, a, b, d in kotak) + "</div>"
    st.markdown(
        f"""
        <div class="hero-box">
            <span class="hero-tag">{LABEL_DASHBOARD}</span>
            <h1 class="hero-h">Klasterisasi Sosial Ekonomi<br>Provinsi Sumatera Barat</h1>
            <div class="hero-p">Pengelompokan {len(klaster)} kabupaten/kota berdasarkan indikator
            sosial-ekonomi rata-rata 2021–2025 dengan metode K-Means.</div>
            <div class="stats">
                <div class="stat"><div class="hs-v">{len(klaster)}</div>
                    <div class="hs-l">Wilayah</div></div>
                <div class="stat"><div class="hs-v">{k}</div>
                    <div class="hs-l">Klaster</div></div>
                <div class="stat"><div class="hs-v">{dbi_txt}</div>
                    <div class="hs-l">Nilai DBI</div></div>
            </div>
        </div>
        {insight_html}
        <div class="menu-t">Pilih menu</div>
        """,
        unsafe_allow_html=True,
    )
    cols = st.columns(len(MENU), gap="medium")
    for col, (kode, (nama, desk)) in zip(cols, MENU.items()):
        with col:
            with kartu(f"nav_{kode}"):
                st.markdown(
                    f'<div class="nav-ic">{svg(kode)}</div>'
                    f'<p class="nav-t">{nama}</p><p class="nav-d">{desk}</p>',
                    unsafe_allow_html=True)
                st.button("Buka →", key=f"go_{kode}", on_click=pindah,
                          args=(kode,), use_container_width=True)
    st.markdown('<div class="foot">K-Means • Evaluasi Davies-Bouldin Index</div>',
                unsafe_allow_html=True)

# ================================================================== PETA
elif halaman == "peta":
    header_halaman("Peta Klaster", f"Sebaran {len(klaster)} wilayah ke dalam {k} klaster")
    peringatan_peta()
    kiri, kanan = st.columns([7, 3], gap="large")
    with kiri:
        with kartu("peta_besar"):
            tampil_peta(680)
    with kanan:
        with kartu("ciri"):
            judul("Ciri Tiap Klaster", "▲ tertinggi dan ▼ terendah dibanding rata-rata")
            kartu_ciri()
            with st.expander("Lihat anggota klaster"):
                for c in range(1, k + 1):
                    st.markdown(f"**Klaster {c}**: " + ", ".join(klaster[klaster == c].index))

# ================================================================== PROFIL
elif halaman == "profil":
    header_halaman("Profil Klaster", "Seperti apa kondisi wilayah di tiap klaster?")
    st.markdown(
        '<div class="how"><b>Cara membaca:</b> kartu di bawah merangkum tiap klaster, '
        'lalu grafik titik membandingkan semuanya. <b>Titik di kanan = kondisi lebih baik</b> '
        'dari rata-rata seluruh wilayah, titik di kiri = lebih buruk. Warna titik sama dengan '
        'warna klaster di peta.</div>',
        unsafe_allow_html=True)

    skor_k = gz.mean(axis=1)
    mx = max(float(skor_k.abs().max()), 0.5)
    kartu_html = ""
    for c in range(1, k + 1):
        unggul, lemah = ringkas(c)
        sk = float(skor_k.loc[c])
        lebar = min(abs(sk) / mx, 1) * 50
        posisi = f"left:50%; width:{lebar:.1f}%" if sk >= 0 else f"right:50%; width:{lebar:.1f}%"
        sk_txt = f"{sk:+.2f}".replace(".", ",")
        chips = "".join(f'<span class="chip">{n}</span>' for n in klaster[klaster == c].index)
        kartu_html += (
            f'<div class="pk" style="--acc:{WARNA[c-1]}">'
            f'<div class="pk-h"><span class="dot"></span>Klaster {c}</div>'
            f'<div class="pk-n">{nama_klaster[c]}</div>'
            f'<div class="pk-top"><span class="pk-big">{int((klaster == c).sum())}</span>'
            f'<span class="pk-m">kabupaten/kota</span></div>'
            f'<div class="pk-k">Kondisi keseluruhan: {sk_txt}</div>'
            f'<div class="meter"><div class="meter-f" style="{posisi}"></div></div>'
            f'<div class="meter-l"><span>Lebih buruk</span><span>Rata-rata</span>'
            f'<span>Lebih baik</span></div>'
            f'<div class="pk-r"><span>Unggul di</span>{", ".join(unggul) or "Belum ada yang menonjol"}</div>'
            f'<div class="pk-r"><span>Perlu perhatian</span>{", ".join(lemah) or "Belum ada yang menonjol"}</div>'
            f'<div class="pk-a">{chips}</div></div>')
    st.markdown(f'<div class="pk-grid" style="--n:{k}">{kartu_html}</div>',
                unsafe_allow_html=True)

    st.write("")
    with kartu("titik"):
        judul("Perbandingan Tiap Indikator",
              "Arahkan kursor ke titik untuk melihat angka rata-rata aslinya")
        st.plotly_chart(fig_titik(470), use_container_width=True, config=CFG)
    st.caption("Nama kelompok dihitung otomatis dari rata-rata skor kondisi semua indikator. "
               "Kemiskinan, pengangguran, dan ketimpangan sudah dibalik agar kanan selalu berarti "
               "lebih baik. Catatan: pengangguran rendah belum tentu berarti ekonomi sehat.")
    with st.expander("Lihat angka rata-rata asli tiap indikator"):
        profil = profil_num.round(4)
        profil.index = [f"Klaster {int(i)} · {nama_klaster[int(i)]}" for i in profil.index]
        profil["Jumlah wilayah"] = klaster.value_counts().sort_index().values
        st.dataframe(profil, use_container_width=True)

# ================================================================== PCA
elif halaman == "pca":
    header_halaman(
        "Visualisasi PCA",
        f"PC1 menjelaskan {var['PC1'].iloc[0]:.2f}% dan PC2 {var['PC2'].iloc[0]:.2f}% varians")
    with kartu("pca"):
        st.plotly_chart(fig_pca(600), use_container_width=True, config=CFG)

# ================================================================== DBI
elif halaman == "dbi":
    header_halaman(
        "Evaluasi DBI",
        f"K optimal = {k_opt} dengan DBI terkecil "
        f"{float(dbi['DBI'].min()):.4f}".replace(".", ","))
    kiri, kanan = st.columns([2, 1], gap="large")
    with kiri:
        with kartu("dbi"):
            judul("Nilai DBI menurut K", "Titik emas = K optimal")
            st.plotly_chart(fig_dbi(420), use_container_width=True, config=CFG)
    with kanan:
        with kartu("dbi_tabel"):
            judul("Tabel DBI")
            st.dataframe(dbi, use_container_width=True, hide_index=True)

# ================================================================== DATA
else:
    header_halaman("Data Hasil Klaster", "Nilai indikator tiap wilayah beserta klasternya")
    with kartu("data"):
        pilih = st.multiselect("Filter klaster", list(range(1, k + 1)),
                               default=list(range(1, k + 1)),
                               format_func=lambda c: f"Klaster {c}")
        tampil = out[out["Klaster"].isin(pilih)].sort_values("Klaster")
        st.dataframe(tabel_berwarna(tampil), use_container_width=True, height=520)
        st.download_button("Unduh CSV", out.to_csv().encode("utf-8"),
                           "hasil_klaster.csv", "text/csv")
