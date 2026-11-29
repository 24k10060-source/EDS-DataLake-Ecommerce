import requests
import pandas as pd
import duckdb
from pathlib import Path

# Lokasi utama proyek
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "dataset" / "raw"
BRONZE_DIR = BASE_DIR / "data_lake" / "bronze" / "external"
SILVER_DIR = BASE_DIR / "data_lake" / "silver" / "external"

DB_PATH = BASE_DIR / "analytics" / "ecommerce.duckdb"

BRONZE_DIR.mkdir(parents=True, exist_ok=True)
SILVER_DIR.mkdir(parents=True, exist_ok=True)

# =====================================
# 1. DATA SOURCE OLIST - CUSTOMER REVIEW
# =====================================

print("\n[1] Mengambil data ulasan pelanggan...")

review_file = RAW_DIR / "olist_order_reviews_dataset.csv"

if not review_file.exists():
    raise FileNotFoundError(
        f"File tidak ditemukan: {review_file}"
    )

reviews = pd.read_csv(review_file)

reviews = reviews.drop_duplicates(subset=["review_id"])

reviews["review_score"] = pd.to_numeric(
    reviews["review_score"], errors="coerce"
)

reviews["review_comment_message"] = (
    reviews["review_comment_message"]
    .fillna("")
    .astype(str)
)

reviews["review_length"] = (
    reviews["review_comment_message"].str.len()
)

# Klasifikasi sederhana berdasarkan skor
reviews["review_sentiment"] = reviews["review_score"].apply(
    lambda x: (
        "Positif" if x >= 4
        else "Negatif" if x <= 2
        else "Netral" if pd.notna(x)
        else "Tidak diketahui"
    )
)

reviews.to_parquet(
    BRONZE_DIR / "olist_reviews.parquet",
    index=False
)

reviews.to_parquet(
    SILVER_DIR / "olist_reviews_clean.parquet",
    index=False
)

print("Jumlah ulasan:", len(reviews))
print("Data ulasan berhasil disimpan.")

# =====================================
# 2. DATA SOURCE IBGE API
# =====================================

print("\n[2] Mengambil data wilayah Brasil dari IBGE...")

ibge_url = "https://brasilapi.com.br/api/ibge/uf/v1"

response = requests.get(ibge_url, timeout=30)
response.raise_for_status()

ibge_data = response.json()

ibge = pd.DataFrame(ibge_data)

ibge = ibge.rename(columns={
    "id": "ibge_id",
    "sigla": "state_code",
    "nome": "state_name",
    "regiao": "region"
})

ibge.to_parquet(
    BRONZE_DIR / "ibge_states.parquet",
    index=False
)

ibge.to_parquet(
    SILVER_DIR / "ibge_states_clean.parquet",
    index=False
)

print("Jumlah wilayah:", len(ibge))
print("Data IBGE berhasil disimpan.")

# =====================================
# 3. DATA SOURCE FRANKFURTER API
# =====================================

print("\n[3] Mengambil data kurs BRL ke USD...")

fx_url = "https://api.frankfurter.dev/v2/rates"

params = {
    "from": "2017-01-01",
    "to": "2018-12-31",
    "base": "BRL",
    "quotes": "USD"
}

response = requests.get(
    fx_url,
    params=params,
    timeout=60
)

response.raise_for_status()

fx_data = response.json()

fx = pd.DataFrame(fx_data)

if fx.empty:
    raise ValueError("Data kurs tidak ditemukan.")

fx["date"] = pd.to_datetime(fx["date"])

fx.to_parquet(
    BRONZE_DIR / "frankfurter_brl_usd.parquet",
    index=False
)

fx.to_parquet(
    SILVER_DIR / "frankfurter_brl_usd_clean.parquet",
    index=False
)

print("Jumlah data kurs:", len(fx))
print("Data Frankfurter berhasil disimpan.")

# =====================================
# 4. MEMASUKKAN DATA KE DUCKDB
# =====================================

print("\n[4] Memasukkan data tambahan ke DuckDB...")

con = duckdb.connect(str(DB_PATH))

con.register("reviews_df", reviews)
con.register("ibge_df", ibge)
con.register("fx_df", fx)

con.execute("""
    CREATE OR REPLACE TABLE silver_reviews AS
    SELECT * FROM reviews_df
""")

con.execute("""
    CREATE OR REPLACE TABLE dim_ibge_states AS
    SELECT * FROM ibge_df
""")

con.execute("""
    CREATE OR REPLACE TABLE dim_exchange_rates AS
    SELECT * FROM fx_df
""")

con.execute("""
    CREATE OR REPLACE TABLE gold_review_summary AS
    SELECT
        review_score,
        review_sentiment,
        COUNT(*) AS total_reviews,
        AVG(review_length) AS average_review_length
    FROM silver_reviews
    GROUP BY review_score, review_sentiment
    ORDER BY review_score
""")

con.close()

print("\n====================================")
print("PENGAMBILAN DATA TAMBAHAN BERHASIL")
print("====================================")
print("1. Olist Customer Reviews")
print("2. IBGE Regional Data")
print("3. Frankfurter Exchange Rates")
print("4. DuckDB Tables Created")
