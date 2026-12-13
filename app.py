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

# Palet klaster: indigo, amber, emerald, pink, cyan, violet, orange, slate, lime, red
WARNA = ["#6366F1", "#F59E0B", "#10B981", "#EC4899", "#06B6D4",
         "#8B5CF6", "#F97316", "#64748B", "#84CC16", "#EF4444"]
KOTA = {"padang", "sawahlunto", "padangpanjang", "bukittinggi", "payakumbuh", "pariaman"}

# Basemap gratis tanpa API key
TILE_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
            "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
TILE_ATTR = "Tiles &copy; Esri"

BERANDA = "beranda"
# kode halaman: (ikon, judul, deskripsi, warna utama, warna lembut)
MENU = {
    "peta": ("🗺️", "Peta Klaster", "Sebaran klaster tiap wilayah pada peta interaktif.",
             "#6366F1", "#EEF2FF"),
    "profil": ("📊", "Profil Klaster", "Radar dan peta panas ciri tiap klaster.",
               "#EC4899", "#FCE7F3"),
    "pca": ("🔵", "Visualisasi PCA", "Posisi wilayah pada dua komponen utama.",
            "#F59E0B", "#FEF3C7"),
    "dbi": ("📉", "Evaluasi DBI", "Penentuan jumlah klaster terbaik.",
            "#10B981", "#D1FAE5"),
    "data": ("📋", "Data", "Tabel lengkap dan unduh hasil klaster.",
             "#06B6D4", "#CFFAFE"),
}

CFG = {"displayModeBar": False}   # sembunyikan toolbar Plotly

# ================================================================== STYLE
st.markdown(
    """
    <style>
    html, body, [class*="css"], .stMarkdown, button, input {
        font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif !important;
    }
    .stApp {
        background:
            radial-gradient(circle at 8% 0%, #E0E7FF 0, transparent 38%),
            radial-gradient(circle at 100% 15%, #FCE7F3 0, transparent 34%),
            #F8FAFC;
    }
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px;}
    #MainMenu, footer {visibility: hidden;}

    /* Sidebar tidak dipakai */
    section[data-testid="stSidebar"],
    div[data-testid="stSidebarCollapsedControl"],
    div[data-testid="collapsedControl"],
    button[data-testid="stSidebarCollapseButton"] {display: none !important;}

    /* ---------- Beranda ---------- */
    .home-c {text-align:center; padding:34px 0 8px 0;}
    .hero-tag {color:#6366F1; font-size:.8rem; font-weight:700; letter-spacing:.18em;
        margin-bottom:16px;}
    .hero-h {color:#1E1B4B; font-size:3.3rem; font-weight:800; line-height:1.12;
        margin:0 0 18px 0; padding:0;}
    .grad {background:linear-gradient(90deg,#4F46E5,#EC4899);
        -webkit-background-clip:text; background-clip:text;
        -webkit-text-fill-color:transparent; color:transparent;}
    .hero-p {color:#475569; font-size:1.05rem; line-height:1.7;
        max-width:640px; margin:0 auto 28px auto;}
    .stats {display:inline-flex; background:#fff; border:1px solid #E5EAF0;
        border-radius:18px; box-shadow:0 4px 18px rgba(30,27,75,.07); margin-bottom:38px;}
    .stat {padding:14px 34px; border-right:1px solid #EEF2F6;}
    .stat:last-child {border-right:none;}
    .hs-v {color:#1E1B4B; font-size:1.9rem; font-weight:700; line-height:1.1;}
    .hs-l {color:#64748B; font-size:.78rem; margin-top:2px;}
    .menu-t {text-align:center; color:#94A3B8; font-size:.78rem; font-weight:700;
        letter-spacing:.16em; text-transform:uppercase; margin-bottom:14px;}
    .foot {text-align:center; color:#94A3B8; font-size:.78rem; margin-top:34px;}

    /* ---------- Kartu menu ---------- */
    .nav-ic {width:56px; height:56px; border-radius:18px; display:grid; place-items:center;
        font-size:1.7rem; margin-bottom:14px; background:var(--soft);}
    .nav-t {color:#1E1B4B; font-weight:700; font-size:1.05rem; margin:0;}
    .nav-d {color:#64748B; font-size:.82rem; margin:4px 0 14px 0; min-height:3.9em; line-height:1.5;}
    div[class*="st-key-card_nav"] {transition: transform .18s ease, box-shadow .18s ease;}
    div[class*="st-key-card_nav"]:hover {
        transform: translateY(-5px); box-shadow:0 14px 30px rgba(30,27,75,.14);
    }

    /* ---------- Judul halaman detail ---------- */
    .ph-t {color:#1E1B4B; font-size:1.9rem; font-weight:800; line-height:1.2; margin:0;}
    .ph-s {color:#64748B; font-size:.95rem; margin:2px 0 18px 0;}

    /* ---------- Kartu umum ---------- */
    div[class*="st-key-card_"] {
        background:#fff !important; border:1px solid #E5EAF0 !important;
        border-radius:20px !important; box-shadow:0 4px 18px rgba(30,27,75,.06);
        padding:12px 14px;
    }
    .ct {color:#1E1B4B; font-weight:700; font-size:1.02rem; margin:0;}
    .cs {color:#94A3B8; font-size:.78rem; margin:0 0 6px 0;}

    /* ---------- Tombol ---------- */
    div.stButton > button {border-radius:12px; font-weight:600; padding:.5rem 1.2rem;}
    div.stButton > button:hover {border-color:#6366F1; color:#4F46E5;}

    /* ---------- Ciri klaster ---------- */
    .cr {border-left:5px solid var(--acc); background:#F8FAFC; border-radius:12px;
        padding:10px 14px; margin-bottom:10px;}
    .cr-h {display:flex; align-items:center; gap:8px; color:#1E1B4B; font-size:.9rem;}
    .cr-n {margin-left:auto; background:var(--acc); color:#fff; font-size:.7rem;
        font-weight:700; padding:1px 9px; border-radius:999px;}
    .cr-t {font-size:.76rem; color:#475569; margin-top:4px; line-height:1.55;}
    .tag {display:inline-block; font-size:.66rem; font-weight:700; padding:0 6px;
        border-radius:5px; margin-right:3px;}
    .tag-up {background:#FEF3C7; color:#B45309;}
    .tag-dn {background:#E0E7FF; color:#4338CA;}
    .dot {width:11px; height:11px; border-radius:50%; background:var(--acc); flex:none;}

    iframe {border-radius:14px;}
    h2, h3, h4 {color:#1E1B4B;}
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
    st.markdown(f'<p class="ph-t">{teks}</p><p class="ph-s">{sub}</p>', unsafe_allow_html=True)


def rapikan(fig, tinggi):
    fig.update_layout(
        template="plotly_white", height=tinggi,
        margin=dict(l=8, r=8, t=10, b=8),
        font=dict(family="Segoe UI, sans-serif", size=12),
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
peta_warna = {f"Klaster {c}": WARNA[c - 1] for c in range(1, k + 1)}

# ================================================================== OLAH PROFIL
profil_num = ind.groupby(klaster).mean()
zc = (profil_num - ind.mean()) / ind.std().replace(0, 1)       # skor-z per klaster
ciri = {}
for c in zc.index:
    s = zc.loc[c].sort_values()
    ciri[int(c)] = (list(s.index[-2:][::-1]), list(s.index[:2]))

z_lab = zc.copy()
z_lab.index = [f"Klaster {int(i)}" for i in z_lab.index]
z_lab.index.name = "Klaster"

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
        highlight_function=lambda f: {"weight": 3, "color": "#1E1B4B", "fillOpacity": 1},
        tooltip=folium.GeoJsonTooltip(
            fields=["Wilayah", "Klaster"], aliases=["Wilayah:", "Klaster:"], sticky=True,
            style=("background-color:white; color:#1E1B4B; font-family:sans-serif; "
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
            f'Klaster {c}<br>' for c in range(1, k + 1))
        + "</div>")
    m.get_root().html.add_child(folium.Element(legenda))
    st_folium(m, height=tinggi, use_container_width=True, returned_objects=[])


def fig_radar(tinggi):
    long = z_lab.reset_index().melt(id_vars="Klaster", var_name="Indikator",
                                    value_name="Skor-z")
    fig = px.line_polar(long, r="Skor-z", theta="Indikator", color="Klaster",
                        line_close=True, color_discrete_map=peta_warna)
    fig.update_traces(fill="toself", opacity=0.5)
    rmin, rmax = float(long["Skor-z"].min()), float(long["Skor-z"].max())
    fig.update_layout(polar=dict(radialaxis=dict(range=[rmin - 0.3, rmax + 0.3])))
    return rapikan(fig, tinggi)


def fig_heat(tinggi):
    skala = [[0, "#4F46E5"], [0.5, "#F8FAFC"], [1, "#F59E0B"]]
    fig = px.imshow(z_lab.T, aspect="auto", text_auto=".2f",
                    color_continuous_scale=skala, color_continuous_midpoint=0,
                    labels=dict(color="Skor-z"))
    fig.update_xaxes(side="top")
    return rapikan(fig, tinggi)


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
    fig.update_traces(line=dict(color="#6366F1", width=3),
                      fillcolor="rgba(99,102,241,.14)", marker=dict(size=8))
    fig.add_scatter(
        x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
        mode="markers", marker=dict(size=16, color="#F59E0B",
                                    line=dict(width=2, color="white")),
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
                <div class="cr-h"><span class="dot"></span><b>Klaster {c}</b>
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
    st.markdown(
        f"""
        <div class="home-c">
            <div class="hero-tag">DASHBOARD ANALISIS</div>
            <h1 class="hero-h">Klasterisasi Kabupaten/Kota<br>
                <span class="grad">Sumatera Barat</span></h1>
            <p class="hero-p">Pengelompokan {len(klaster)} wilayah berdasarkan indikator
            sosial-ekonomi rata-rata 2021–2025 dengan metode K-Means.</p>
            <div class="stats">
                <div class="stat"><div class="hs-v">{len(klaster)}</div>
                    <div class="hs-l">Wilayah</div></div>
                <div class="stat"><div class="hs-v">{k}</div>
                    <div class="hs-l">Klaster</div></div>
                <div class="stat"><div class="hs-v">{dbi_txt}</div>
                    <div class="hs-l">Nilai DBI</div></div>
            </div>
        </div>
        <div class="menu-t">Pilih menu</div>
        """,
        unsafe_allow_html=True,
    )
    cols = st.columns(len(MENU), gap="medium")
    for col, (kode, (ikon, nama, desk, acc, soft)) in zip(cols, MENU.items()):
        with col:
            with kartu(f"nav_{kode}"):
                st.markdown(
                    f'<div class="nav-ic" style="--soft:{soft}">{ikon}</div>'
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
    header_halaman("Profil Klaster", "Karakteristik indikator pada tiap klaster")
    a, b_ = st.columns(2, gap="large")
    with a:
        with kartu("radar"):
            judul("Radar", "Skor-z: positif = di atas rata-rata seluruh wilayah")
            st.plotly_chart(fig_radar(440), use_container_width=True, config=CFG)
    with b_:
        with kartu("heat"):
            judul("Peta Panas", "Oranye di atas rata-rata, biru-ungu di bawah")
            st.plotly_chart(fig_heat(440), use_container_width=True, config=CFG)
    with st.expander("Lihat tabel rata-rata indikator"):
        profil = profil_num.round(4)
        profil.index = [f"Klaster {int(i)}" for i in profil.index]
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
            judul("Nilai DBI menurut K", "Titik kuning = K optimal")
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
        st.download_button("⬇️ Unduh CSV", out.to_csv().encode("utf-8"),
                           "hasil_klaster.csv", "text/csv")
