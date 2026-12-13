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
    html, body, [class*="css"], .stMarkdown, button, input {
        font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif !important;
    }
    .stApp {background: #F1F4F9;}
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 1600px;}
    #MainMenu, footer {visibility: hidden;}

    /* ---------- Sidebar ---------- */
    section[data-testid="stSidebar"] {background: #0F172A;}
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] label p,
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#E2E8F0 !important;}
    .brand {display:flex; align-items:center; gap:10px; margin-bottom:18px;}
    .brand-ic {width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
        background:linear-gradient(135deg,#14B8A6,#0EA5E9); font-size:1.3rem;}
    .brand-t {color:#fff; font-weight:700; line-height:1.15; font-size:1rem;}
    .brand-s {color:#94A3B8; font-size:.72rem;}
    .sb-box {background:#1E293B; border:1px solid #334155; border-radius:12px;
        padding:12px 14px; margin-top:14px; color:#CBD5E1; font-size:.8rem; line-height:1.5;}

    /* ---------- Topbar ---------- */
    .topbar {
        display:flex; justify-content:space-between; align-items:center; gap:16px;
        background: linear-gradient(110deg, #0F172A 0%, #115E59 100%);
        border-radius:16px; padding:16px 26px; margin-bottom:16px;
        box-shadow:0 6px 18px rgba(15,23,42,.18);
    }
    .tb-title {color:#fff; font-size:1.45rem; font-weight:700; line-height:1.2;}
    .tb-sub {color:#99F6E4; font-size:.85rem; margin-top:2px;}
    .chip {display:inline-block; background:rgba(255,255,255,.12);
        border:1px solid rgba(255,255,255,.22); color:#fff; border-radius:999px;
        padding:4px 12px; font-size:.74rem; font-weight:600; margin-left:6px;}

    /* ---------- KPI ---------- */
    .kpi {
        background:#fff; border-radius:16px; padding:14px 18px; min-height:112px;
        border:1px solid #E5EAF0; border-left:5px solid var(--acc);
        box-shadow:0 1px 3px rgba(16,24,40,.06);
    }
    .kpi-top {display:flex; justify-content:space-between; align-items:center;}
    .kpi-l {color:#64748B; font-size:.72rem; font-weight:700; letter-spacing:.06em;
        text-transform:uppercase; white-space:nowrap;}
    .kpi-ic {width:32px; height:32px; border-radius:10px; display:grid; place-items:center;
        background:var(--acc); color:#fff; font-size:1rem; flex:none;}
    .kpi-v {color:#0F172A; font-size:2rem; font-weight:700; line-height:1.15; margin-top:4px;}
    .kpi-s {color:#94A3B8; font-size:.75rem; margin-top:2px;}

    /* ---------- Kartu ---------- */
    div[class*="st-key-card_"] {
        background:#fff !important; border:1px solid #E5EAF0 !important;
        border-radius:16px !important; box-shadow:0 1px 3px rgba(16,24,40,.06);
        padding:6px 8px;
    }
    .ct {color:#0F172A; font-weight:700; font-size:1rem; margin:0;}
    .cs {color:#94A3B8; font-size:.76rem; margin:0 0 6px 0;}

    /* ---------- Ciri klaster ---------- */
    .cr {border-left:5px solid var(--acc); background:#F8FAFC; border-radius:10px;
        padding:9px 12px; margin-bottom:9px;}
    .cr-h {display:flex; align-items:center; gap:8px; color:#0F172A; font-size:.88rem;}
    .cr-n {margin-left:auto; background:var(--acc); color:#fff; font-size:.7rem;
        font-weight:700; padding:1px 9px; border-radius:999px;}
    .cr-t {font-size:.75rem; color:#475569; margin-top:4px; line-height:1.5;}
    .tag {display:inline-block; font-size:.66rem; font-weight:700; padding:0 6px;
        border-radius:5px; margin-right:3px;}
    .tag-up {background:#FEE2E2; color:#B91C1C;}
    .tag-dn {background:#DBEAFE; color:#1D4ED8;}
    .dot {width:11px; height:11px; border-radius:50%; background:var(--acc); flex:none;}

    iframe {border-radius:12px;}
    h2, h3, h4 {color:#0F172A;}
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


def kartu(nama):
    """Kartu putih berbingkai; key dipakai CSS (fallback ke bingkai bawaan)."""
    try:
        return st.container(border=True, key=f"card_{nama}")
    except TypeError:
        return st.container(border=True)


def judul(teks, sub=""):
    st.markdown(f'<p class="ct">{teks}</p><p class="cs">{sub}</p>', unsafe_allow_html=True)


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


ind, lab, dbi, pca, var = muat_data()
gdf_all = muat_peta()

ks = [int(c.split("=")[1]) for c in lab.columns]
k_opt = int(dbi.loc[dbi["DBI"].idxmin(), "K"])

# ================================================================== SIDEBAR
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-ic">📊</div><div>'
        '<div class="brand-t">Klaster Sumbar</div>'
        '<div class="brand-s">Dashboard K-Means</div></div></div>',
        unsafe_allow_html=True,
    )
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
ukuran = klaster.value_counts().sort_index()

# ---- gabungkan peta dengan hasil klaster ----
nama_data = {kunci(n): n for n in klaster.index}
gdf = gdf_all.copy()
gdf["Wilayah"] = gdf["kunci"].map(nama_data)
gdf = gdf[gdf["Wilayah"].notna()].copy()
gdf["Klaster"] = gdf["Wilayah"].map(klaster).astype(int)

# ================================================================== TOPBAR + KPI
st.markdown(
    """
    <div class="topbar">
        <div>
            <div class="tb-title">Klasterisasi Kabupaten/Kota Sumatera Barat</div>
            <div class="tb-sub">Pengelompokan wilayah berdasarkan indikator sosial-ekonomi</div>
        </div>
        <div><span class="chip">K-Means</span><span class="chip">2021–2025</span>
        <span class="chip">DBI</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

hilang = sorted(set(klaster.index) - set(gdf["Wilayah"]))
if hilang:
    st.warning("Wilayah ini belum cocok dengan file peta: " + ", ".join(hilang))
    with st.expander("Nama di file peta (untuk dicocokkan)"):
        st.write(sorted(gdf_all[KOLOM_NAMA_PETA].astype(str).unique()))

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("📍", "Wilayah", len(klaster), "Kabupaten/Kota dianalisis", "#0EA5E9"),
            unsafe_allow_html=True)
k2.markdown(kpi("🧩", "Klaster (K)", k, "Jumlah klaster dipilih", "#14B8A6"),
            unsafe_allow_html=True)
k3.markdown(kpi("📐", "Nilai DBI", f"{dbi_k:.4f}".replace(".", ","),
                "Semakin kecil semakin baik", "#F97316"), unsafe_allow_html=True)
k4.markdown(kpi("🏆", "K optimal", k_opt,
                "✓ sedang dipilih" if k == k_opt else "DBI terkecil", "#EAB308"),
            unsafe_allow_html=True)
st.write("")

# ================================================================== BARIS 1 : PETA + RINGKASAN
col_peta, col_kanan = st.columns([6.2, 3.8])

with col_peta:
    with kartu("peta"):
        judul("Peta Sebaran Klaster", "Arahkan kursor ke wilayah untuk melihat detail")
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
                "weight": 3, "color": "#0F172A", "fillOpacity": 1},
            tooltip=folium.GeoJsonTooltip(
                fields=["Wilayah", "Klaster"], aliases=["Wilayah:", "Klaster:"],
                sticky=True,
                style=("background-color:white; color:#0F172A; font-family:sans-serif; "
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
        st_folium(m, height=590, use_container_width=True, returned_objects=[])

with col_kanan:
    with kartu("komposisi"):
        judul("Komposisi Klaster", "Jumlah wilayah pada tiap klaster")
        dn = ukuran.rename_axis("c").reset_index(name="n")
        dn["Klaster"] = dn["c"].map(lambda c: f"Klaster {int(c)}")
        fig = px.pie(dn, names="Klaster", values="n", hole=0.62, color="Klaster",
                     color_discrete_map=peta_warna)
        fig.update_traces(textinfo="value", textfont_size=13,
                          marker=dict(line=dict(color="#FFFFFF", width=3)))
        fig.add_annotation(text=f"<b>{len(klaster)}</b><br>wilayah", showarrow=False,
                           font=dict(size=17, color="#0F172A"))
        rapikan(fig, 250)
        st.plotly_chart(fig, use_container_width=True)

    with kartu("ciri"):
        judul("Ciri Tiap Klaster", "Dibandingkan rata-rata seluruh wilayah")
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

# ================================================================== BARIS 2 : RADAR + PCA + DBI
z_lab = zc.copy()
z_lab.index = [f"Klaster {int(i)}" for i in z_lab.index]
z_lab.index.name = "Klaster"

r1, r2, r3 = st.columns([1, 1.25, 1])

with r1:
    with kartu("radar"):
        judul("Profil Klaster", "Radar skor-z per indikator")
        long = z_lab.reset_index().melt(id_vars="Klaster", var_name="Indikator",
                                        value_name="Skor-z")
        fig = px.line_polar(long, r="Skor-z", theta="Indikator", color="Klaster",
                            line_close=True, color_discrete_map=peta_warna)
        fig.update_traces(fill="toself", opacity=0.5)
        rmin, rmax = float(long["Skor-z"].min()), float(long["Skor-z"].max())
        fig.update_layout(polar=dict(radialaxis=dict(range=[rmin - 0.3, rmax + 0.3])))
        rapikan(fig, 350)
        st.plotly_chart(fig, use_container_width=True)

with r2:
    with kartu("pca"):
        judul("Visualisasi PCA", "Sebaran wilayah pada dua komponen utama")
        d = pca.copy()
        d["Klaster"] = klaster.astype(str)
        d["Wilayah"] = d.index
        fig = px.scatter(
            d.sort_values("Klaster"), x="PC1", y="PC2", color="Klaster",
            text="Wilayah", hover_name="Wilayah",
            color_discrete_map={str(c): WARNA[c - 1] for c in range(1, k + 1)},
            labels={"PC1": f"PC1 ({var['PC1'].iloc[0]:.2f}%)",
                    "PC2": f"PC2 ({var['PC2'].iloc[0]:.2f}%)"})
        fig.update_traces(textposition="top center", textfont_size=9,
                          marker=dict(size=13, line=dict(width=2, color="white")))
        rapikan(fig, 350)
        st.plotly_chart(fig, use_container_width=True)

with r3:
    with kartu("dbi"):
        judul("Evaluasi DBI", "Pemilihan jumlah klaster terbaik")
        fig = px.area(dbi, x="K", y="DBI", markers=True)
        fig.update_traces(line=dict(color="#14B8A6", width=3),
                          fillcolor="rgba(20,184,166,.15)", marker=dict(size=8))
        fig.add_scatter(
            x=[k_opt], y=[float(dbi.loc[dbi["K"] == k_opt, "DBI"].iloc[0])],
            mode="markers", marker=dict(size=16, color="#F97316",
                                        line=dict(width=2, color="white")),
            name="K optimal")
        fig.add_scatter(x=[k], y=[dbi_k], mode="markers",
                        marker=dict(size=10, color="#0F172A", symbol="diamond"),
                        name="K terpilih")
        fig.update_xaxes(dtick=1)
        rapikan(fig, 350)
        st.plotly_chart(fig, use_container_width=True)

# ================================================================== BARIS 3 : HEATMAP + TABEL
h1, h2 = st.columns([1, 1.45])

with h1:
    with kartu("heat"):
        judul("Peta Panas Indikator", "Merah di atas rata-rata, biru di bawah rata-rata")
        fig = px.imshow(z_lab.T, aspect="auto", text_auto=".2f",
                        color_continuous_scale="RdBu_r", color_continuous_midpoint=0,
                        labels=dict(color="Skor-z"))
        fig.update_xaxes(side="top")
        rapikan(fig, 400)
        st.plotly_chart(fig, use_container_width=True)

with h2:
    with kartu("tabel"):
        judul("Data Hasil Klaster", "Nilai indikator tiap wilayah, diurutkan per klaster")
        out = ind.copy()
        out.insert(0, "Klaster", klaster)
        tampil = out.sort_values("Klaster")

        def warnai(v):
            return (f"background-color:{WARNA[int(v) - 1]}; color:white; "
                    "font-weight:700; text-align:center")

        sty = tampil.style.format(precision=3)
        if hasattr(sty, "map"):
            sty = sty.map(warnai, subset=["Klaster"])
        else:
            sty = sty.applymap(warnai, subset=["Klaster"])
        st.dataframe(sty, use_container_width=True, height=330)
        st.download_button("⬇️ Unduh CSV", out.to_csv().encode("utf-8"),
                           "hasil_klaster.csv", "text/csv")
