import re
import pandas as pd
import geopandas as gpd
import folium
import streamlit as st
import plotly.express as px
from streamlit_folium import st_folium

st.set_page_config(page_title="Klasterisasi Sumatera Barat", layout="wide")

DATA = "data_dashboard.xlsx"
PETA = "peta_sumbar.geojson"
KOLOM_NAMA_PETA = "nama"

WARNA = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00",
         "#56B4E9", "#F0E442", "#999999", "#882255", "#44AA99"]
KOTA = {"padang", "sawahlunto", "padangpanjang", "bukittinggi", "payakumbuh", "pariaman"}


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


ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

ks = [int(c.split("=")[1]) for c in lab.columns]
k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])

st.title("Klasterisasi Kabupaten/Kota Sumatera Barat")
st.caption("K-Means, rata-rata indikator 2021–2025, evaluasi Davies-Bouldin Index")

k = st.sidebar.selectbox("Jumlah klaster (K)", ks, index=ks.index(k_opt))
dbi_k = float(dbi.loc[dbi["K"] == k, "DBI"].iloc[0])
st.sidebar.metric("DBI pada K terpilih", f"{dbi_k:.4f}".replace(".", ","))
st.sidebar.caption(f"K optimal (DBI terkecil): {k_opt}")

klaster = lab[f"K={k}"]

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
    ["Peta klaster", "Profil klaster", "Visualisasi PCA", "Evaluasi DBI", "Data"])

with tab1:
    kiri, kanan = st.columns([3, 1])
    with kiri:
        b = gdf.total_bounds
        m = folium.Map(tiles="cartodbpositron", zoom_start=7)
        folium.GeoJson(
            gdf[["Wilayah", "Klaster", "geometry"]],
            style_function=lambda f: {
                "fillColor": WARNA[f["properties"]["Klaster"] - 1],
                "color": "#333333", "weight": 0.8, "fillOpacity": 0.85},
            tooltip=folium.GeoJsonTooltip(fields=["Wilayah", "Klaster"],
                                          aliases=["Wilayah", "Klaster"]),
        ).add_to(m)
        m.fit_bounds([[b[1], b[0]], [b[3], b[2]]])
        st_folium(m, height=520, use_container_width=True, returned_objects=[])
    with kanan:
        st.subheader("Legenda")
        for c in range(1, k + 1):
            n = int((klaster == c).sum())
            st.markdown(
                f"<span style='display:inline-block;width:14px;height:14px;"
                f"background:{WARNA[c-1]};border-radius:3px;margin-right:6px'></span>"
                f"Klaster {c} ({n} wilayah)", unsafe_allow_html=True)

with tab2:
    st.subheader(f"Rata-rata indikator per klaster (K = {k})")
    profil = ind.groupby(klaster).mean().round(4)
    profil.index = [f"Klaster {i}" for i in profil.index]
    profil["Jumlah wilayah"] = klaster.value_counts().sort_index().values
    st.dataframe(profil, use_container_width=True)
    pilih = st.selectbox("Lihat anggota klaster", range(1, k + 1),
                         format_func=lambda c: f"Klaster {c}")
    st.write(", ".join(klaster[klaster == pilih].index))

with tab3:
    d = pca.copy()
    d["Klaster"] = klaster.astype(str)
    d["Wilayah"] = d.index
    fig = px.scatter(d.sort_values("Klaster"), x="PC1", y="PC2", color="Klaster",
                     text="Wilayah", hover_name="Wilayah",
                     color_discrete_sequence=WARNA,
                     labels={"PC1": f"PC1 ({var['PC1'][0]:.2f}%)",
                             "PC2": f"PC2 ({var['PC2'][0]:.2f}%)"})
    fig.update_traces(textposition="top center", textfont_size=9, marker_size=9)
    fig.update_layout(height=520, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    fig = px.line(dbi, x="K", y="DBI", markers=True)
    fig.add_scatter(x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
                    mode="markers", marker=dict(size=14, color="#D55E00"),
                    name="K optimal")
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(dbi, use_container_width=True, hide_index=True)

with tab5:
    out = ind.copy()
    out.insert(0, "Klaster", klaster)
    st.dataframe(out.sort_values("Klaster"), use_container_width=True)
    st.download_button("Unduh CSV", out.to_csv().encode("utf-8"),
                       "hasil_klaster.csv", "text/csv")
