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
    initial_sidebar_state="expanded",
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

BERANDA = "🏠 Beranda"
HALAMAN = [BERANDA, "🗺️ Peta Klaster", "📊 Profil Klaster",
           "🔵 Visualisasi PCA", "📉 Evaluasi DBI", "📋 Data"]
DESKRIPSI = {
    "🗺️ Peta Klaster": "Sebaran klaster tiap wilayah pada peta interaktif.",
    "📊 Profil Klaster": "Radar dan peta panas ciri tiap klaster.",
    "🔵 Visualisasi PCA": "Posisi wilayah pada dua komponen utama.",
    "📉 Evaluasi DBI": "Penentuan jumlah klaster terbaik.",
    "📋 Data": "Tabel lengkap dan unduh hasil klaster.",
}

# ================================================================== STYLE
st.markdown(
    """
    <style>
    html, body, [class*="css"], .stMarkdown, button, input {
        font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif !important;
    }
    .stApp {background: #F8FAFC;}
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1500px;}
    #MainMenu, footer {visibility: hidden;}

    /* ---------- Sidebar terang ---------- */
    section[data-testid="stSidebar"] {background:#FFFFFF; border-right:1px solid #E2E8F0;}
    .brand {display:flex; align-items:center; gap:10px; margin-bottom:16px;}
    .brand-ic {width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
        background:linear-gradient(135deg,#6366F1,#8B5CF6); font-size:1.3rem;}
    .brand-t {color:#1E1B4B; font-weight:700; line-height:1.15; font-size:1rem;}
    .brand-s {color:#94A3B8; font-size:.72rem;}
    .sb-label {color:#94A3B8; font-size:.7rem; font-weight:700; letter-spacing:.08em;
        text-transform:uppercase; margin:16px 0 4px 0;}
    .sb-box {background:#EEF2FF; border:1px solid #E0E7FF; border-radius:12px;
        padding:12px 14px; margin-top:14px; color:#3730A3; font-size:.8rem; line-height:1.5;}

    /* ---------- Hero Beranda ---------- */
    .hero {
        background: linear-gradient(135deg, #EEF2FF 0%, #FFFFFF 75%);
        border:1px solid #E0E7FF; border-radius:24px;
        padding:52px 52px 40px 52px; margin-bottom:26px;
    }
    .hero-tag {color:#4F46E5; font-size:.78rem; font-weight:700; letter-spacing:.14em;
        margin-bottom:12px;}
    .hero h1 {color:#1E1B4B; font-size:2.7rem; font-weight:700; line-height:1.15;
        margin:0 0 14px 0; padding:0;}
    .hero p {color:#475569; font-size:1.02rem; max-width:680px; margin:0; line-height:1.65;}
    .hero-stats {display:flex; gap:48px; margin-top:32px; flex-wrap:wrap;}
    .hs-v {color:#1E1B4B; font-size:2.1rem; font-weight:700; line-height:1.1;}
    .hs-l {color:#64748B; font-size:.8rem; margin-top:2px;}

    /* ---------- Topbar halaman detail ---------- */
    .topbar {
        background:#FFFFFF; border:1px solid #E5EAF0; border-left:6px solid #6366F1;
        border-radius:14px; padding:14px 24px; margin-bottom:16px;
    }
    .tb-title {color:#1E1B4B; font-size:1.4rem; font-weight:700; line-height:1.2;}
    .tb-sub {color:#64748B; font-size:.85rem; margin-top:2px;}

    /* ---------- KPI ---------- */
    .kpi {
        background:#fff; border-radius:16px; padding:14px 18px; min-height:112px;
        border:1px solid #E5EAF0; border-left:5px solid var(--acc);
        box-shadow:0 1px 3px rgba(16,24,40,.05);
    }
    .kpi-top {display:flex; justify-content:space-between; align-items:center;}
    .kpi-l {color:#64748B; font-size:.72rem; font-weight:700; letter-spacing:.06em;
        text-transform:uppercase; white-space:nowrap;}
    .kpi-ic {width:32px; height:32px; border-radius:10px; display:grid; place-items:center;
        background:var(--acc); color:#fff; font-size:1rem; flex:none;}
    .kpi-v {color:#1E1B4B; font-size:2rem; font-weight:700; line-height:1.15; margin-top:4px;}
    .kpi-s {color:#94A3B8; font-size:.75rem; margin-top:2px;}

    /* ---------- Kartu ---------- */
    div[class*="st-key-card_"] {
        background:#fff !important; border:1px solid #E5EAF0 !important;
        border-radius:16px !important; box-shadow:0 1px 3px rgba(16,24,40,.05);
        padding:6px 8px;
    }
    .ct {color:#1E1B4B; font-weight:700; font-size:1rem; margin:0;}
    .cs {color:#94A3B8; font-size:.76rem; margin:0 0 6px 0;}
    .nav-ic {width:46px; height:46px; border-radius:14px; background:#EEF2FF;
        display:grid; place-items:center; font-size:1.4rem; margin-bottom:10px;}
    .nav-t {color:#1E1B4B; font-weight:700; font-size:.98rem; margin:0;}
    .nav-d {color:#64748B; font-size:.78rem; margin:2px 0 10px 0; min-height:2.8em; line-height:1.45;}
    div.stButton > button {border-radius:10px; font-weight:600;}
    div.stButton > button:hover {border-color:#6366F1; color:#4F46E5;}

    /* ---------- Ciri klaster ---------- */
    .cr {border-left:5px solid var(--acc); background:#F8FAFC; border-radius:10px;
        padding:9px 12px; margin-bottom:9px;}
    .cr-h {display:flex; align-items:center; gap:8px; color:#1E1B4B; font-size:.88rem;}
    .cr-n {margin-left:auto; background:var(--acc); color:#fff; font-size:.7rem;
        font-weight:700; padding:1px 9px; border-radius:999px;}
    .cr-t {font-size:.75rem; color:#475569; margin-top:4px; line-height:1.5;}
    .tag {display:inline-block; font-size:.66rem; font-weight:700; padding:0 6px;
        border-radius:5px; margin-right:3px;}
    .tag-up {background:#FEF3C7; color:#B45309;}
    .tag-dn {background:#E0E7FF; color:#4338CA;}
    .dot {width:11px; height:11px; border-radius:50%; background:var(--acc); flex:none;}

    iframe {border-radius:12px;}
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


def topbar(teks, sub):
    st.markdown(f'<div class="topbar"><div class="tb-title">{teks}</div>'
                f'<div class="tb-sub">{sub}</div></div>', unsafe_allow_html=True)


def kpi(ikon, label, nilai, sub, warna):
    return (f'<div class="kpi" style="--acc:{warna}"><div class="kpi-top">'
            f'<span class="kpi-l">{label}</span><span class="kpi-ic">{ikon}</span></div>'
            f'<div class="kpi-v">{nilai}</div><div class="kpi-s">{sub}</div></div>')


def rapikan(fig, tinggi):
    fig.update_layout(
        template="plotly_white", height=tinggi,
        margin=dict(l=8, r=8, t=10, b=8),
        font=dict(family="Segoe UI, sans-serif", size=12),
        legend=dict(orientation="h", yanchor="top", y=-0.08, x=0.5, xanchor="center"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def pindah(h):
    st.session_state["halaman"] = h


# ================================================================== MUAT DATA
ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

ks = [int(c.split("=")[1]) for c in lab.columns]
k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])

if "halaman" not in st.session_state:
    st.session_state["halaman"] = BERANDA

# ================================================================== SIDEBAR
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-ic">📊</div><div>'
        '<div class="brand-t">Klaster Sumbar</div>'
        '<div class="brand-s">Dashboard K-Means</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sb-label">Menu</div>', unsafe_allow_html=True)
    halaman = st.radio("Menu", HALAMAN, key="halaman", label_visibility="collapsed")

    st.markdown('<div class="sb-label">Pengaturan</div>', unsafe_allow_html=True)
    k = st.selectbox("Jumlah klaster (K)", ks, index=ks.index(k_opt))
    dbi_k = float(dbi.loc[dbi["K"] == k, "DBI"].iloc[0])
    if k == k_opt:
        status = "✅ K ini adalah <b>K optimal</b> (DBI terkecil)."
    else:
        status = f"ℹ️ K optimal menurut DBI adalah <b>{k_opt}</b>."
    st.markdown(
        f'<div class="sb-box">{status}<br><br>Semakin kecil nilai DBI, '
        "semakin baik pemisahan antar klaster.</div>",
        unsafe_allow_html=True,
    )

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
    fig.add_scatter(x=[k], y=[dbi_k], mode="markers",
                    marker=dict(size=10, color="#1E1B4B", symbol="diamond"),
                    name="K terpilih")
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

# ================================================================== HALAMAN: BERANDA
if halaman == BERANDA:
    dbi_txt = f"{dbi_k:.4f}".replace(".", ",")
    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-tag">DASHBOARD ANALISIS</div>
            <h1>Klasterisasi Kabupaten/Kota<br>Sumatera Barat</h1>
            <p>Pengelompokan {len(klaster)} wilayah berdasarkan indikator sosial-ekonomi
            rata-rata 2021–2025 dengan metode K-Means. Pilih jumlah klaster di sidebar,
            lalu jelajahi hasilnya melalui menu di bawah.</p>
            <div class="hero-stats">
                <div><div class="hs-v">{len(klaster)}</div><div class="hs-l">Wilayah</div></div>
                <div><div class="hs-v">{k}</div><div class="hs-l">Klaster (K)</div></div>
                <div><div class="hs-v">{dbi_txt}</div><div class="hs-l">Nilai DBI</div></div>
                <div><div class="hs-v">{k_opt}</div><div class="hs-l">K optimal</div></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    peringatan_peta()

    st.markdown('<p class="ct" style="margin-bottom:8px">Jelajahi analisis</p>',
                unsafe_allow_html=True)
    cols = st.columns(len(DESKRIPSI))
    for col, (h, desk) in zip(cols, DESKRIPSI.items()):
        with col:
            with kartu(f"nav{HALAMAN.index(h)}"):
                ikon, nama = h.split(" ", 1)
                st.markdown(
                    f'<div class="nav-ic">{ikon}</div>'
                    f'<p class="nav-t">{nama}</p><p class="nav-d">{desk}</p>',
                    unsafe_allow_html=True)
                st.button("Buka →", key=f"go_{HALAMAN.index(h)}",
                          on_click=pindah, args=(h,), use_container_width=True)

# ================================================================== HALAMAN: PETA
elif halaman == "🗺️ Peta Klaster":
    topbar("Peta Klaster", f"Sebaran {len(klaster)} wilayah ke dalam {k} klaster")
    peringatan_peta()
    kiri, kanan = st.columns([6.5, 3.5])
    with kiri:
        with kartu("peta_besar"):
            judul("Peta Sebaran Klaster", "Arahkan kursor ke wilayah untuk melihat detail")
            tampil_peta(680)
    with kanan:
        with kartu("ciri"):
            judul("Ciri Tiap Klaster", "Dibandingkan rata-rata seluruh wilayah")
            kartu_ciri()
        with kartu("anggota"):
            judul("Anggota Klaster")
            for c in range(1, k + 1):
                with st.expander(f"Klaster {c} ({int((klaster == c).sum())} wilayah)"):
                    st.write(", ".join(klaster[klaster == c].index))

# ================================================================== HALAMAN: PROFIL
elif halaman == "📊 Profil Klaster":
    topbar("Profil Klaster", "Karakteristik indikator pada tiap klaster")
    a, b_ = st.columns(2)
    with a:
        with kartu("radar"):
            judul("Radar Profil Klaster", "Skor-z: positif = di atas rata-rata seluruh wilayah")
            st.plotly_chart(fig_radar(430), use_container_width=True)
    with b_:
        with kartu("heat"):
            judul("Peta Panas Indikator", "Oranye di atas rata-rata, biru-ungu di bawah rata-rata")
            st.plotly_chart(fig_heat(430), use_container_width=True)
    with kartu("rata"):
        judul("Rata-rata Indikator per Klaster")
        profil = profil_num.round(4)
        profil.index = [f"Klaster {int(i)}" for i in profil.index]
        profil["Jumlah wilayah"] = klaster.value_counts().sort_index().values
        st.dataframe(profil, use_container_width=True)

# ================================================================== HALAMAN: PCA
elif halaman == "🔵 Visualisasi PCA":
    topbar("Visualisasi PCA", "Sebaran wilayah pada dua komponen utama")
    kiri, kanan = st.columns([7, 3])
    with kiri:
        with kartu("pca"):
            judul("Plot PCA", "Setiap titik adalah satu kabupaten/kota")
            st.plotly_chart(fig_pca(560), use_container_width=True)
    with kanan:
        with kartu("var"):
            judul("Varians yang Dijelaskan")
            st.markdown(kpi("📈", "PC1", f"{var['PC1'].iloc[0]:.2f}%",
                            "Komponen utama pertama", "#6366F1"), unsafe_allow_html=True)
            st.write("")
            st.markdown(kpi("📉", "PC2", f"{var['PC2'].iloc[0]:.2f}%",
                            "Komponen utama kedua", "#10B981"), unsafe_allow_html=True)
            st.caption("Semakin dekat dua titik, semakin mirip karakteristik wilayahnya.")

# ================================================================== HALAMAN: DBI
elif halaman == "📉 Evaluasi DBI":
    topbar("Evaluasi DBI", "Davies-Bouldin Index untuk menentukan jumlah klaster terbaik")
    kiri, kanan = st.columns([2, 1])
    with kiri:
        with kartu("dbi"):
            judul("Nilai DBI menurut K", "Titik kuning = K optimal, belah ketupat = K terpilih")
            st.plotly_chart(fig_dbi(430), use_container_width=True)
    with kanan:
        with kartu("dbi_tabel"):
            judul("Tabel DBI")
            st.dataframe(dbi, use_container_width=True, hide_index=True)
            st.info(f"K optimal = **{k_opt}** dengan DBI terkecil "
                    f"**{float(dbi['DBI'].min()):.4f}**".replace(".", ","))

# ================================================================== HALAMAN: DATA
else:
    topbar("Data Hasil Klaster", "Nilai indikator tiap wilayah beserta klasternya")
    with kartu("data"):
        pilih = st.multiselect("Filter klaster", list(range(1, k + 1)),
                               default=list(range(1, k + 1)),
                               format_func=lambda c: f"Klaster {c}")
        tampil = out[out["Klaster"].isin(pilih)].sort_values("Klaster")
        st.dataframe(tabel_berwarna(tampil), use_container_width=True, height=520)
        st.download_button("⬇️ Unduh CSV", out.to_csv().encode("utf-8"),
                           "hasil_klaster.csv", "text/csv")
