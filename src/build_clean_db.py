import time
from pathlib import Path

import duckdb

con = duckdb.connect("data/ecommerce.duckdb")

for f in ["sql/schema.sql", "sql/load_clean.sql"]:
    t0 = time.time()
    con.execute(Path(f).read_text(encoding="utf-8"))
    print(f"ran {f} in {time.time() - t0:.1f}s")

# expected row counts come from the profiling step
EXPECTED = {
    "customers": 279_199, "categories": 7, "products": 2_000, "sellers": 500,
    "orders": 1_000_000, "order_items": 2_199_819, "payments": 1_149_371,
    "order_reviews": 933_748, "geolocation": 11_500,
}
print("\nrow counts")
for table, expected in EXPECTED.items():
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    status = "OK" if n == expected else f"MISMATCH (expected {expected:,})"
    print(f"  {table:15s} {n:>10,}  {status}")

print("\nsanity checks")
zip_var = con.execute(
    "SELECT COUNT(*) FROM (SELECT customer_unique_id FROM raw_customers "
    "GROUP BY 1 HAVING COUNT(DISTINCT customer_zip_code_prefix) > 1)"
).fetchone()[0]
print(f"  customers with more than one zip prefix: {zip_var}")

rev = con.execute(
    "SELECT ROUND(SUM(i.price), 2) FROM orders o "
    "JOIN order_items i ON o.order_id = i.order_id WHERE o.order_status = 'delivered'"
).fetchone()[0]
print(f"  delivered revenue (net of discount, no freight): {rev:,.2f}")

con.close()