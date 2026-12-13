import re
import pandas as pd
import geopandas as gpd
import folium
import streamlit as st
import plotly.express as px
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Klasterisasi Sumatera Barat",
    page_icon="🗺️",
    layout="wide",
)

DATA = "data_dashboard.xlsx"
PETA = "peta_sumbar.geojson"
KOLOM_NAMA_PETA = "nama"

WARNA = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00",
         "#56B4E9", "#F0E442", "#999999", "#882255", "#44AA99"]
KOTA = {"padang", "sawahlunto", "padangpanjang", "bukittinggi", "payakumbuh", "pariaman"}

# Basemap gratis tanpa API key
TILE_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
            "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
TILE_ATTR = "Tiles &copy; Esri"

# ================================================================== STYLE
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stMarkdown, button, input, select {
        font-family: 'Poppins', sans-serif !important;
    }
    .stApp {background: linear-gradient(180deg, #EEF5F4 0%, #F8FBFB 60%);}
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1.2rem; max-width: 1450px;}
    #MainMenu, footer {visibility: hidden;}

    /* ---------- Sidebar gelap ---------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B3C49 0%, #14635F 100%);
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] label p,
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #FFFFFF !important;
    }
    .sb-box {
        background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18);
        border-radius: 14px; padding: 12px 14px; margin-top: 14px;
        color: #fff; font-size: .82rem; line-height: 1.5;
    }

    /* ---------- Hero ---------- */
    .hero {
        position: relative; overflow: hidden;
        background: linear-gradient(120deg, #0B3C49 0%, #14635F 55%, #1FA37A 100%);
        color: #fff; padding: 30px 36px; border-radius: 22px;
        margin-bottom: 18px; box-shadow: 0 10px 30px rgba(11,60,73,.25);
    }
    .hero::before {content:""; position:absolute; right:-60px; top:-80px;
        width:280px; height:280px; border-radius:50%; background:rgba(255,255,255,.08);}
    .hero::after {content:""; position:absolute; right:120px; bottom:-110px;
        width:240px; height:240px; border-radius:50%; background:rgba(255,255,255,.06);}
    .hero h1 {color:#fff; font-size:2rem; font-weight:700; margin:0 0 6px 0; padding:0;}
    .hero p {color:rgba(255,255,255,.85); margin:0 0 14px 0; font-size:.95rem;}
    .chip {display:inline-block; background:rgba(255,255,255,.16);
        border:1px solid rgba(255,255,255,.28); color:#fff; border-radius:999px;
        padding:4px 14px; font-size:.78rem; font-weight:500; margin-right:8px;}

    /* ---------- KPI ---------- */
    .kpi {
        display:flex; align-items:center; gap:16px; background:#fff;
        border-radius:18px; padding:18px 20px; border-bottom: 4px solid var(--acc);
        box-shadow: 0 4px 16px rgba(15,76,92,.08);
    }
    .kpi-ic {width:54px; height:54px; border-radius:15px; background:var(--acc);
        color:#fff; display:grid; place-items:center; font-size:1.5rem; flex:none;}
    .kpi-l {color:#6B7280; font-size:.8rem; font-weight:500;}
    .kpi-v {color:#0B3C49; font-size:1.8rem; font-weight:700; line-height:1.15;}

    /* ---------- Banner ringkasan ---------- */
    .banner {
        background:#fff; border-left:6px solid #1FA37A; border-radius:14px;
        padding:14px 20px; margin:18px 0 6px 0; color:#1F2937; font-size:.92rem;
        box-shadow: 0 3px 12px rgba(0,0,0,.05);
    }

    /* ---------- Tab pil ---------- */
    div[data-baseweb="tab-list"] {
        gap:6px; background:#E1EDEB; padding:6px; border-radius:16px;
    }
    div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {display:none;}
    button[data-baseweb="tab"] {
        border-radius:11px; padding:8px 18px; height:auto; background:transparent;
    }
    button[data-baseweb="tab"] p {font-weight:600; margin:0; color:#2F5D62;}
    button[data-baseweb="tab"][aria-selected="true"] {
        background:#14635F; box-shadow:0 3px 10px rgba(20,99,95,.35);
    }
    button[data-baseweb="tab"][aria-selected="true"] p {color:#fff;}

    /* ---------- Kartu klaster ---------- */
    .cl-card {
        background:#fff; border-radius:16px; padding:14px 16px; margin-bottom:12px;
        border-left:7px solid var(--acc); box-shadow:0 3px 12px rgba(0,0,0,.06);
    }
    .cl-head {display:flex; align-items:center; gap:8px; margin-bottom:8px; color:#111827;}
    .cl-dot {width:14px; height:14px; border-radius:50%; background:var(--acc); flex:none;}
    .cl-n {margin-left:auto; font-size:.75rem; background:var(--acc); color:#fff;
        padding:2px 10px; border-radius:999px; font-weight:600;}
    .cl-row {font-size:.78rem; color:#374151; margin-top:4px; line-height:1.45;}
    .tag {display:inline-block; font-size:.68rem; font-weight:600; padding:1px 8px;
        border-radius:6px; margin-right:4px;}
    .tag-up {background:#FEE2E2; color:#B91C1C;}
    .tag-dn {background:#DBEAFE; color:#1D4ED8;}

    /* ---------- Peta & grafik ---------- */
    iframe {border-radius:18px; box-shadow:0 6px 22px rgba(0,0,0,.10);}
    div[data-testid="stPlotlyChart"] {
        background:#fff; border-radius:18px; padding:8px;
        box-shadow:0 4px 16px rgba(0,0,0,.06);
    }
    div[data-testid="stDataFrame"] {
        border-radius:14px; overflow:hidden; box-shadow:0 4px 16px rgba(0,0,0,.06);
    }
    h2, h3, h4 {color:#0B3C49; font-weight:700;}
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


def rapikan_plot(fig, tinggi=520):
    fig.update_layout(
        template="plotly_white",
        height=tinggi,
        margin=dict(l=10, r=10, t=30, b=10),
        font=dict(family="Poppins, sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def kpi(ikon, label, nilai, warna):
    return (f'<div class="kpi" style="--acc:{warna}"><div class="kpi-ic">{ikon}</div>'
            f'<div><div class="kpi-l">{label}</div><div class="kpi-v">{nilai}</div></div></div>')


ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

ks = [int(c.split("=")[1]) for c in lab.columns]
k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])

# ================================================================== SIDEBAR
with st.sidebar:
    st.markdown("### ⚙️ Pengaturan")
    k = st.selectbox("Jumlah klaster (K)", ks, index=ks.index(k_opt))
    dbi_k = float(dbi.loc[dbi["K"] == k, "DBI"].iloc[0])

    if k == k_opt:
        status = "✅ K ini adalah <b>K optimal</b> (DBI terkecil)."
    else:
        status = f"ℹ️ K optimal menurut DBI adalah <b>{k_opt}</b>."
    st.markdown(
        f'<div class="sb-box">{status}<br><br>'
        "Semakin kecil nilai DBI, semakin baik pemisahan antar klaster.</div>",
        unsafe_allow_html=True,
    )

klaster = lab[f"K={k}"]

# ================================================================== PROFIL (dipakai banyak bagian)
profil_num = ind.groupby(klaster).mean()
zc = (profil_num - ind.mean()) / ind.std().replace(0, 1)   # skor-z per klaster

ciri = {}
for c in zc.index:
    s = zc.loc[c].sort_values()
    ciri[int(c)] = (list(s.index[-2:][::-1]), list(s.index[:2]))

# ================================================================== HEADER
st.markdown(
    """
    <div class="hero">
        <h1>🗺️ Klasterisasi Kabupaten/Kota Sumatera Barat</h1>
        <p>Pengelompokan wilayah berdasarkan indikator sosial-ekonomi</p>
        <span class="chip">K-Means</span>
        <span class="chip">Rata-rata 2021–2025</span>
        <span class="chip">Davies-Bouldin Index</span>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3, c4 = st.columns(4)
c1.markdown(kpi("📍", "Jumlah wilayah", len(klaster), "#14635F"), unsafe_allow_html=True)
c2.markdown(kpi("🧩", "Jumlah klaster (K)", k, "#0072B2"), unsafe_allow_html=True)
c3.markdown(kpi("📐", "DBI pada K terpilih", f"{dbi_k:.4f}".replace(".", ","), "#D55E00"),
            unsafe_allow_html=True)
c4.markdown(kpi("🏆", "K optimal", k_opt, "#E69F00"), unsafe_allow_html=True)

ukuran = klaster.value_counts().sort_index()
ringkas = " • ".join(f"<b>Klaster {i}</b>: {n} wilayah" for i, n in ukuran.items())
st.markdown(
    f'<div class="banner">Pada K = {k}, {len(klaster)} wilayah terbagi menjadi: {ringkas}.</div>',
    unsafe_allow_html=True,
)

# ---- gabungkan peta dengan hasil klaster ----
nama_data = {kunci(n): n for n in klaster.index}
gdf = gdf_all.copy()
gdf["Wilayah"] = gdf["kunci"].map(nama_data)
gdf = gdf[gdf["Wilayah"].notna()].copy()
gdf["Klaster"] = gdf["Wilayah"].map(klaster).astype(int)

hilang = sorted(set(klaster.index) - set(gdf["Wilayah"]))
if hilang:
    st.warning("Wilayah ini belum cocok dengan file peta: " + ", ".join(hilang))
    with st.expander("Nama di file peta (untuk dicocokkan)"):
        st.write(sorted(gdf_all[KOLOM_NAMA_PETA].astype(str).unique()))

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["🗺️ Peta klaster", "📊 Profil klaster", "🔵 Visualisasi PCA",
     "📉 Evaluasi DBI", "📋 Data"])

# ================================================================== TAB 1
with tab1:
    kiri, kanan = st.columns([2.6, 1.4])
    with kiri:
        b = gdf.total_bounds
        m = folium.Map(tiles=None, zoom_start=7, control_scale=True)
        folium.TileLayer(tiles=TILE_URL, attr=TILE_ATTR, name="Esri Light Gray",
                         max_zoom=16).add_to(m)
        folium.GeoJson(
            gdf[["Wilayah", "Klaster", "geometry"]],
            style_function=lambda f: {
                "fillColor": WARNA[f["properties"]["Klaster"] - 1],
                "color": "#FFFFFF", "weight": 1.3, "fillOpacity": 0.9},
            highlight_function=lambda f: {
                "weight": 3, "color": "#111827", "fillOpacity": 1},
            tooltip=folium.GeoJsonTooltip(
                fields=["Wilayah", "Klaster"],
                aliases=["Wilayah:", "Klaster:"],
                sticky=True,
                style=("background-color:white; color:#1F2937; "
                       "font-family:sans-serif; font-size:13px; "
                       "padding:8px 12px; border-radius:10px; "
                       "box-shadow:0 2px 8px rgba(0,0,0,.25);")),
        ).add_to(m)
        m.fit_bounds([[b[1], b[0]], [b[3], b[2]]])
        st_folium(m, height=600, use_container_width=True, returned_objects=[])

    with kanan:
        st.markdown("#### Ciri tiap klaster")
        for c in range(1, k + 1):
            if c not in ciri:
                continue
            tinggi, rendah = ciri[c]
            n = int((klaster == c).sum())
            st.markdown(
                f"""
                <div class="cl-card" style="--acc:{WARNA[c-1]}">
                    <div class="cl-head"><span class="cl-dot"></span>
                        <b>Klaster {c}</b><span class="cl-n">{n} wilayah</span></div>
                    <div class="cl-row"><span class="tag tag-up">▲ Tertinggi</span>{", ".join(tinggi)}</div>
                    <div class="cl-row"><span class="tag tag-dn">▼ Terendah</span>{", ".join(rendah)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander(f"Anggota klaster {c}"):
                st.write(", ".join(klaster[klaster == c].index))

# ================================================================== TAB 2
with tab2:
    z_lab = zc.copy()
    z_lab.index = [f"Klaster {int(i)}" for i in z_lab.index]
    z_lab.index.name = "Klaster"
    peta_warna = {f"Klaster {c}": WARNA[c - 1] for c in range(1, k + 1)}

    st.caption("Skor-z membandingkan rata-rata klaster dengan rata-rata seluruh wilayah. "
               "Positif = di atas rata-rata, negatif = di bawah rata-rata.")
    a, b_ = st.columns(2)
    with a:
        st.markdown("#### Radar profil klaster")
        long = z_lab.reset_index().melt(id_vars="Klaster", var_name="Indikator",
                                        value_name="Skor-z")
        fig = px.line_polar(long, r="Skor-z", theta="Indikator", color="Klaster",
                            line_close=True, color_discrete_map=peta_warna)
        fig.update_traces(fill="toself", opacity=0.55)
        rmin, rmax = float(long["Skor-z"].min()), float(long["Skor-z"].max())
        fig.update_layout(polar=dict(radialaxis=dict(range=[rmin - 0.3, rmax + 0.3])))
        rapikan_plot(fig, 480)
        st.plotly_chart(fig, use_container_width=True)
    with b_:
        st.markdown("#### Peta panas indikator")
        fig = px.imshow(z_lab.T, aspect="auto", text_auto=".2f",
                        color_continuous_scale="RdBu_r", color_continuous_midpoint=0,
                        labels=dict(color="Skor-z"))
        fig.update_xaxes(side="top")
        rapikan_plot(fig, 480)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Tabel rata-rata indikator")
    profil = profil_num.round(4)
    profil.index = [f"Klaster {int(i)}" for i in profil.index]
    profil["Jumlah wilayah"] = klaster.value_counts().sort_index().values
    st.dataframe(profil, use_container_width=True)

# ================================================================== TAB 3
with tab3:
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
    rapikan_plot(fig, 580)
    st.plotly_chart(fig, use_container_width=True)

# ================================================================== TAB 4
with tab4:
    cc1, cc2 = st.columns([2, 1])
    with cc1:
        fig = px.area(dbi, x="K", y="DBI", markers=True)
        fig.update_traces(line=dict(color="#14635F", width=3),
                          fillcolor="rgba(31,163,122,.15)", marker=dict(size=9))
        fig.add_scatter(
            x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
            mode="markers", marker=dict(size=17, color="#D55E00",
                                        line=dict(width=2, color="white")),
            name="K optimal")
        fig.add_scatter(
            x=[k], y=[dbi_k], mode="markers",
            marker=dict(size=11, color="#111827", symbol="diamond"),
            name="K terpilih")
        fig.update_xaxes(dtick=1)
        rapikan_plot(fig, 440)
        st.plotly_chart(fig, use_container_width=True)
    with cc2:
        st.markdown("#### Nilai DBI")
        st.dataframe(dbi, use_container_width=True, hide_index=True)
        st.info(f"K optimal = **{k_opt}** dengan DBI terkecil "
                f"**{float(dbi['DBI'].min()):.4f}**".replace(".", ","))

# ================================================================== TAB 5
with tab5:
    pilih = st.multiselect("Filter klaster", list(range(1, k + 1)),
                           default=list(range(1, k + 1)),
                           format_func=lambda c: f"Klaster {c}")
    out = ind.copy()
    out.insert(0, "Klaster", klaster)
    tampil = out[out["Klaster"].isin(pilih)].sort_values("Klaster")

    def warnai(v):
        return (f"background-color:{WARNA[int(v) - 1]}; color:white; "
                "font-weight:700; text-align:center")

    sty = tampil.style.format(precision=3)
    if hasattr(sty, "map"):
        sty = sty.map(warnai, subset=["Klaster"])
    else:
        sty = sty.applymap(warnai, subset=["Klaster"])
    st.dataframe(sty, use_container_width=True, height=520)

    st.download_button("⬇️ Unduh CSV", out.to_csv().encode("utf-8"),
                       "hasil_klaster.csv", "text/csv")
