import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
from pathlib import Path

# =====================================
# KONFIGURASI
# =====================================

st.set_page_config(
    page_title="E-Commerce Data Lake Dashboard",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "analytics" / "ecommerce.duckdb"

SILVER_PATH = (
    BASE_DIR / "data_lake" /
    "silver" / "ecommerce_silver.parquet"
)

st.title("📊 E-Commerce Analytics Dashboard")
st.caption(
    "Enterprise Data System - Olist E-Commerce"
)

# =====================================
# KONEKSI DATABASE
# =====================================

@st.cache_data
def load_sales():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    query = """
        SELECT *
        FROM read_parquet(?)
    """

    df = con.execute(
        query, [str(SILVER_PATH)]
    ).df()

    con.close()
    return df

@st.cache_data
def load_reviews():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    df = con.execute("""
        SELECT *
        FROM silver_reviews
    """).df()

    con.close()
    return df

df = load_sales()

# =====================================
# PERSIAPAN DATA
# =====================================

df["order_purchase_timestamp"] = pd.to_datetime(
    df["order_purchase_timestamp"],
    errors="coerce"
)

df["price"] = pd.to_numeric(
    df["price"], errors="coerce"
)

df["order_id"] = df["order_id"].astype(str)

df["product_category_name"] = (
    df["product_category_name"]
    .fillna("Unknown")
)

df = df.dropna(
    subset=["order_purchase_timestamp", "price"]
)

df["bulan"] = (
    df["order_purchase_timestamp"]
    .dt.to_period("M")
    .astype(str)
)

# =====================================
# FILTER
# =====================================

st.sidebar.header("Filter Dashboard")

months = sorted(df["bulan"].unique())

selected_month = st.sidebar.selectbox(
    "Pilih Bulan",
    ["Semua Bulan"] + months
)

if selected_month != "Semua Bulan":
    filtered = df[df["bulan"] == selected_month]
else:
    filtered = df.copy()

# =====================================
# KPI
# =====================================

total_transaksi = filtered["order_id"].nunique()

total_item = len(filtered)

total_penjualan = filtered["price"].sum()

rata_harga = filtered["price"].mean()

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Transaksi",
    f"{total_transaksi:,}"
)

c2.metric(
    "Total Item",
    f"{total_item:,}"
)

c3.metric(
    "Total Penjualan",
    f"R$ {total_penjualan:,.2f}"
)

c4.metric(
    "Rata-rata Harga",
    f"R$ {rata_harga:,.2f}"
)

st.divider()

# =====================================
# GRAFIK PENJUALAN BULANAN
# =====================================

st.subheader("1. Tren Penjualan Bulanan")

monthly = (
    filtered.groupby("bulan", as_index=False)
    .agg(total_penjualan=("price", "sum"))
)

fig_month = px.line(
    monthly,
    x="bulan",
    y="total_penjualan",
    markers=True,
    title="Tren Penjualan Bulanan"
)

st.plotly_chart(
    fig_month,
    use_container_width=True
)

# =====================================
# GRAFIK KATEGORI
# =====================================

st.subheader("2. Penjualan Berdasarkan Kategori")

category = (
    filtered.groupby("product_category_name")
    .agg(total_penjualan=("price", "sum"))
    .reset_index()
    .sort_values(
        "total_penjualan",
        ascending=False
    )
    .head(10)
)

fig_category = px.bar(
    category,
    x="product_category_name",
    y="total_penjualan",
    title="10 Kategori dengan Penjualan Tertinggi"
)

st.plotly_chart(
    fig_category,
    use_container_width=True
)

# =====================================
# PRODUK TERLARIS
# =====================================

st.subheader("3. Produk Terlaris")

top_products = (
    filtered.groupby("product_id")
    .size()
    .reset_index(name="jumlah_terjual")
    .sort_values(
        "jumlah_terjual",
        ascending=False
    )
    .head(10)
)

fig_product = px.bar(
    top_products,
    x="product_id",
    y="jumlah_terjual",
    title="10 Produk Terlaris"
)

st.plotly_chart(
    fig_product,
    use_container_width=True
)

# =====================================
# ULASAN PELANGGAN
# =====================================

st.subheader("4. Analisis Ulasan Pelanggan")

try:
    reviews = load_reviews()

    review_summary = (
        reviews.groupby("review_sentiment")
        .size()
        .reset_index(name="jumlah")
    )

    fig_review = px.pie(
        review_summary,
        names="review_sentiment",
        values="jumlah",
        title="Distribusi Penilaian Pelanggan"
    )

    st.plotly_chart(
        fig_review,
        use_container_width=True
    )

    average_score = reviews["review_score"].mean()

    st.metric(
        "Rata-rata Rating Pelanggan",
        f"{average_score:.2f} / 5"
    )

except Exception as e:
    st.warning(
        f"Data ulasan belum tersedia: {e}"
    )

# =====================================
# TABEL DATA
# =====================================

st.subheader("5. Data Penjualan")

st.dataframe(
    filtered.head(100),
    use_container_width=True
)

st.caption(
    "Sumber: Olist, IBGE, dan Frankfurter API. "
    "Dashboard menggunakan data historis yang telah diproses."
)