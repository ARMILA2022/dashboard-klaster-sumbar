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

# Basemap gratis tanpa API key (menggantikan cartodbpositron yang kini butuh key)
TILE_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
            "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
TILE_ATTR = "Tiles &copy; Esri"

# ------------------------------------------------------------------ STYLE
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.4rem; max-width: 1400px;}

    /* Header */
    .hero {
        background: linear-gradient(135deg, #0F4C5C 0%, #1B7F79 100%);
        color: #fff; padding: 26px 32px; border-radius: 18px;
        margin-bottom: 20px; box-shadow: 0 6px 20px rgba(15,76,92,.18);
    }
    .hero h1 {color:#fff; font-size: 1.9rem; margin: 0 0 6px 0; padding: 0;}
    .hero p  {color: rgba(255,255,255,.85); margin: 0; font-size: .95rem;}

    /* Kartu metrik */
    div[data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #E5E7EB;
        border-left: 5px solid #1B7F79; border-radius: 14px;
        padding: 14px 18px; box-shadow: 0 2px 8px rgba(0,0,0,.04);
    }
    div[data-testid="stMetric"] label {color:#6B7280;}
    div[data-testid="stMetricValue"] {color:#0F4C5C; font-weight: 700;}

    /* Tab */
    button[data-baseweb="tab"] {font-weight: 600; font-size: .95rem;}
    button[data-baseweb="tab"][aria-selected="true"] {color:#1B7F79;}

    /* Kartu legenda */
    .lg-card {
        background:#fff; border:1px solid #E5E7EB; border-radius:12px;
        padding:10px 14px; margin-bottom:10px;
        display:flex; align-items:center; gap:12px;
        box-shadow: 0 1px 5px rgba(0,0,0,.04);
    }
    .lg-dot {width:18px; height:18px; border-radius:50%; flex:none;}
    .lg-title {font-weight:700; color:#1F2937; line-height:1.2;}
    .lg-sub {font-size:.8rem; color:#6B7280;}

    /* Badge */
    .badge {display:inline-block; padding:3px 10px; border-radius:999px;
            font-size:.78rem; font-weight:600;}
    .badge-ok {background:#DCFCE7; color:#166534;}
    .badge-no {background:#FEF3C7; color:#92400E;}

    section[data-testid="stSidebar"] {background:#F3F7F6;}
    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------ DATA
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
        font=dict(family="Inter, Segoe UI, sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

ks = [int(c.split("=")[1]) for c in lab.columns]
k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])

# ------------------------------------------------------------------ SIDEBAR
with st.sidebar:
    st.markdown("### ⚙️ Pengaturan")
    k = st.selectbox("Jumlah klaster (K)", ks, index=ks.index(k_opt))
    dbi_k = float(dbi.loc[dbi["K"] == k, "DBI"].iloc[0])

    if k == k_opt:
        st.markdown('<span class="badge badge-ok">✔ K optimal (DBI terkecil)</span>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<span class="badge badge-no">K optimal adalah {k_opt}</span>',
                    unsafe_allow_html=True)
    st.markdown("---")
    st.caption("Semakin kecil nilai DBI, semakin baik pemisahan antar klaster.")

klaster = lab[f"K={k}"]

# ------------------------------------------------------------------ HEADER
st.markdown(
    """
    <div class="hero">
        <h1>🗺️ Klasterisasi Kabupaten/Kota Sumatera Barat</h1>
        <p>K-Means • Rata-rata indikator 2021–2025 • Evaluasi Davies-Bouldin Index (DBI)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Jumlah wilayah", len(klaster))
m2.metric("Jumlah klaster (K)", k)
m3.metric("DBI pada K terpilih", f"{dbi_k:.4f}".replace(".", ","))
m4.metric("K optimal", k_opt)
st.write("")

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

# ------------------------------------------------------------------ TAB 1
with tab1:
    kiri, kanan = st.columns([3, 1])
    with kiri:
        b = gdf.total_bounds
        m = folium.Map(tiles=None, zoom_start=7, control_scale=True)
        folium.TileLayer(tiles=TILE_URL, attr=TILE_ATTR, name="Esri Light Gray",
                         max_zoom=16).add_to(m)
        folium.GeoJson(
            gdf[["Wilayah", "Klaster", "geometry"]],
            style_function=lambda f: {
                "fillColor": WARNA[f["properties"]["Klaster"] - 1],
                "color": "#FFFFFF", "weight": 1.2, "fillOpacity": 0.88},
            highlight_function=lambda f: {
                "weight": 3, "color": "#111827", "fillOpacity": 0.98},
            tooltip=folium.GeoJsonTooltip(
                fields=["Wilayah", "Klaster"],
                aliases=["Wilayah:", "Klaster:"],
                sticky=True,
                style=("background-color:white; color:#1F2937; "
                       "font-family:sans-serif; font-size:13px; "
                       "padding:8px 10px; border-radius:8px; "
                       "box-shadow:0 2px 8px rgba(0,0,0,.2);")),
        ).add_to(m)
        m.fit_bounds([[b[1], b[0]], [b[3], b[2]]])
        st_folium(m, height=560, use_container_width=True, returned_objects=[])

    with kanan:
        st.markdown("#### Legenda")
        for c in range(1, k + 1):
            anggota = klaster[klaster == c].index
            st.markdown(
                f"""
                <div class="lg-card">
                    <div class="lg-dot" style="background:{WARNA[c-1]}"></div>
                    <div>
                        <div class="lg-title">Klaster {c}</div>
                        <div class="lg-sub">{len(anggota)} wilayah</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander(f"Anggota klaster {c}"):
                st.write(", ".join(anggota))

# ------------------------------------------------------------------ TAB 2
with tab2:
    st.subheader(f"Rata-rata indikator per klaster (K = {k})")
    profil_num = ind.groupby(klaster).mean()

    # Heatmap: nilai dibandingkan dengan rata-rata seluruh wilayah (z-score)
    z = (profil_num - ind.mean()) / ind.std().replace(0, 1)
    z.index = [f"Klaster {i}" for i in z.index]
    fig = px.imshow(
        z.T, aspect="auto", text_auto=".2f",
        color_continuous_scale="RdBu_r", color_continuous_midpoint=0,
        labels=dict(color="Skor-z"),
    )
    fig.update_xaxes(side="top")
    rapikan_plot(fig, tinggi=max(320, 38 * len(z.columns) + 120))
    st.caption("Merah = di atas rata-rata seluruh wilayah, biru = di bawah rata-rata.")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("##### Tabel nilai rata-rata")
    profil = profil_num.round(4)
    profil.index = [f"Klaster {i}" for i in profil.index]
    profil["Jumlah wilayah"] = klaster.value_counts().sort_index().values
    st.dataframe(profil, use_container_width=True)

    pilih = st.selectbox("Lihat anggota klaster", range(1, k + 1),
                         format_func=lambda c: f"Klaster {c}")
    st.info(", ".join(klaster[klaster == pilih].index))

# ------------------------------------------------------------------ TAB 3
with tab3:
    d = pca.copy()
    d["Klaster"] = klaster.astype(str)
    d["Wilayah"] = d.index
    fig = px.scatter(
        d.sort_values("Klaster"), x="PC1", y="PC2", color="Klaster",
        text="Wilayah", hover_name="Wilayah",
        color_discrete_sequence=WARNA,
        labels={"PC1": f"PC1 ({var['PC1'].iloc[0]:.2f}%)",
                "PC2": f"PC2 ({var['PC2'].iloc[0]:.2f}%)"})
    fig.update_traces(textposition="top center", textfont_size=10,
                      marker=dict(size=12, line=dict(width=1, color="white")))
    rapikan_plot(fig, 560)
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------ TAB 4
with tab4:
    c1, c2 = st.columns([2, 1])
    with c1:
        fig = px.line(dbi, x="K", y="DBI", markers=True)
        fig.update_traces(line=dict(color="#1B7F79", width=3), marker=dict(size=9))
        fig.add_scatter(
            x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
            mode="markers", marker=dict(size=16, color="#D55E00",
                                        line=dict(width=2, color="white")),
            name="K optimal")
        fig.add_scatter(
            x=[k], y=[dbi_k], mode="markers",
            marker=dict(size=11, color="#111827", symbol="diamond"),
            name="K terpilih")
        fig.update_xaxes(dtick=1)
        rapikan_plot(fig, 430)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("##### Nilai DBI")
        st.dataframe(dbi, use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ TAB 5
with tab5:
    out = ind.copy()
    out.insert(0, "Klaster", klaster)
    st.dataframe(out.sort_values("Klaster"), use_container_width=True)
    st.download_button("⬇️ Unduh CSV", out.to_csv().encode("utf-8"),
                       "hasil_klaster.csv", "text/csv")
