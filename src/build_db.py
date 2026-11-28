import duckdb
from pathlib import Path

RAW = Path("data/raw")
DB = "data/ecommerce.duckdb"
TABLES = ["customers", "geolocation", "order_items", "order_payments",
          "order_reviews", "orders", "products", "sellers"]

con = duckdb.connect(DB)
for t in TABLES:
    path = (RAW / f"{t}.csv").as_posix()
    con.execute(f"CREATE OR REPLACE TABLE raw_{t} AS "
                f"SELECT * FROM read_csv_auto('{path}', sample_size=-1)")
    n = con.execute(f"SELECT COUNT(*) FROM raw_{t}").fetchone()[0]
    cols = con.execute(f"DESCRIBE raw_{t}").fetchall()
    print(f"\n=== raw_{t}: {n:,} rows, {len(cols)} columns ===")
    for c in cols:
        print(f"  {c[0]:35s} {c[1]}")
con.close()