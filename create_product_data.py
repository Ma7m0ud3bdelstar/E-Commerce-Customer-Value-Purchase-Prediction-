
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent

RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "app" / "data"
OUTPUT.mkdir(parents=True, exist_ok=True)

products = (RAW / "products.csv").as_posix()
items = (RAW / "order_items.csv").as_posix()
orders = (RAW / "orders.csv").as_posix()

product_output = (OUTPUT / "product_metrics.parquet").as_posix()
monthly_output = (OUTPUT / "monthly_product_metrics.parquet").as_posix()

con = duckdb.connect()

try:
    con.execute(f"""
        CREATE VIEW products AS
        SELECT * FROM read_csv_auto('{products}')
    """)

    con.execute(f"""
        CREATE VIEW items AS
        SELECT * FROM read_csv_auto('{items}')
    """)

    con.execute(f"""
        CREATE VIEW orders AS
        SELECT * FROM read_csv_auto('{orders}')
    """)

    con.execute("""
        COPY (
            SELECT
                p.product_id,
                p.product_name,
                p.product_category_name AS category,
                p.product_brand AS brand,
                p.price AS catalog_price,
                p.cost,
                COUNT(*) AS units_sold,
                COUNT(DISTINCT oi.order_id) AS orders_count,
                SUM(oi.price) AS revenue,
                SUM(oi.price - p.cost) AS gross_profit,
                AVG(oi.price) AS avg_selling_price,
                SUM(oi.price - p.cost) /
                    NULLIF(SUM(oi.price), 0) * 100
                    AS gross_margin_pct
            FROM items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.order_status = 'delivered'
            GROUP BY ALL
        )
        TO ? (FORMAT PARQUET, COMPRESSION ZSTD)
    """, [str(product_output)])

    con.execute("""
        COPY (
            SELECT
                DATE_TRUNC(
                    'month',
                    o.order_purchase_timestamp
                ) AS month,
                COUNT(*) AS units_sold,
                COUNT(DISTINCT oi.order_id) AS orders_count,
                SUM(oi.price) AS revenue,
                SUM(oi.price - p.cost) AS gross_profit
            FROM items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.order_status = 'delivered'
            GROUP BY 1
            ORDER BY 1
        )
        TO ? (FORMAT PARQUET, COMPRESSION ZSTD)
    """, [str(monthly_output)])

    print("Product rows:",
          con.execute(
              "SELECT COUNT(*) FROM read_parquet(?)",
              [str(product_output)]
          ).fetchone()[0])

    print("Monthly rows:",
          con.execute(
              "SELECT COUNT(*) FROM read_parquet(?)",
              [str(monthly_output)]
          ).fetchone()[0])

    print("Files created successfully.")

finally:
    con.close()
