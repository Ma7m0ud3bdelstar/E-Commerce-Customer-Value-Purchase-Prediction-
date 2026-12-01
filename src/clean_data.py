import time
from pathlib import Path

import duckdb
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)

con = duckdb.connect("data/ecommerce.duckdb")
t0 = time.time()
con.execute(Path("sql/orders_enriched.sql").read_text(encoding="utf-8"))
print(f"built orders_enriched in {time.time() - t0:.1f}s")
df = con.execute("SELECT * FROM orders_enriched").df()
con.close()
print(f"shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

# ---------------------------------------------------------------- 1) integrity
print("\n--- integrity checks (all should be 0, except 'delivered without review') ---")
checks = {
    "duplicate order_id": df["order_id"].duplicated().sum(),
    "items_value <= 0": (df["items_value"] <= 0).sum(),
    "paid != items + freight (tolerance 0.05)":
        ((df["total_paid"] - (df["items_value"] + df["freight_value"])).abs() > 0.05).sum(),
    "delivered but no delivery_days": (df["is_delivered"] & df["delivery_days"].isna()).sum(),
    "not delivered but has delivery_days": (~df["is_delivered"] & df["delivery_days"].notna()).sum(),
    "review on a not delivered order": (~df["is_delivered"] & df["review_score"].notna()).sum(),
    "delivered without review": (df["is_delivered"] & df["review_score"].isna()).sum(),
    "negative delivery_days": (df["delivery_days"] < 0).sum(),
}
for name, value in checks.items():
    print(f"  {name:45s} {int(value):>10,}")

# ------------------------------------------------------------ 2) missing values
print("\n--- missing values (only columns that have missing values) ---")
miss = df.isna().sum()
miss = miss[miss > 0]
print(pd.DataFrame({"missing": miss, "pct": (100 * miss / len(df)).round(2)}).to_string())
print("decision: these are structural (canceled orders are never delivered or reviewed); kept as NULL, not imputed")

# ---------------------------------------------------------------- 3) outliers
print("\n--- outlier report (values are kept, nothing is dropped) ---")
rows = []
for c in ["items_value", "freight_value", "total_paid", "profit", "n_items", "delivery_days"]:
    s = df[c].dropna().astype(float)
    q1, q3 = s.quantile([0.25, 0.75])
    fence = q3 + 1.5 * (q3 - q1)
    rows.append({"column": c, "p1": s.quantile(0.01), "median": s.median(),
                 "p99": s.quantile(0.99), "max": s.max(),
                 "above_iqr_fence": int((s > fence).sum()),
                 "pct_above_fence": 100 * (s > fence).mean()})
print(pd.DataFrame(rows).round(2).to_string(index=False))

# --------------------------------------------------------- 4) reliability flag
n_bad = int((~df["status_reliable"]).sum())
print(f"\norders with unreliable status (purchased on/after 2025-12-01): {n_bad:,}")

# ------------------------------------------------------------------ 5) dtypes
for c in ["order_status", "main_category", "main_payment_type"]:
    df[c] = df[c].astype("category")
for c in df.select_dtypes("integer").columns:
    df[c] = pd.to_numeric(df[c], downcast="integer")

# -------------------------------------------------------------------- 6) save
out = Path("data/processed/orders_clean.parquet")
out.parent.mkdir(parents=True, exist_ok=True)
df.to_parquet(out, index=False)
mem = df.memory_usage(deep=True).sum() / 1e6
print(f"\nsaved {out} ({out.stat().st_size / 1e6:.1f} MB on disk, {mem:.0f} MB in memory)")
print("\ncolumns:")
print(df.dtypes.to_string())