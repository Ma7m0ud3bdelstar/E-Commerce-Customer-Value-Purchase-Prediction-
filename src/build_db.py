from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "ecommerce.duckdb"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"

con = duckdb.connect(str(DB_PATH))

# 1. Create normalized schema
con.execute(SCHEMA_PATH.read_text(encoding="utf-8"))

# 2. Populate tables in foreign-key order
con.execute("""
INSERT INTO customers
SELECT
    customer_unique_id,
    ANY_VALUE(customer_name),
    ANY_VALUE(customer_gender),
    ANY_VALUE(customer_age),
    ANY_VALUE(customer_zip_code_prefix),
    ANY_VALUE(customer_city),
    ANY_VALUE(customer_state),
    ANY_VALUE(customer_segment)
FROM raw_customers
GROUP BY customer_unique_id;
""")

con.execute("""
INSERT INTO categories
SELECT
    ROW_NUMBER() OVER (ORDER BY product_category_name) AS category_id,
    product_category_name
FROM (
    SELECT DISTINCT product_category_name
    FROM raw_products
    WHERE product_category_name IS NOT NULL
);
""")

con.execute("""
INSERT INTO products
SELECT
    p.product_id,
    c.category_id,
    p.product_name,
    p.product_brand,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,
    p.cost,
    p.price
FROM raw_products p
LEFT JOIN categories c
    ON p.product_category_name = c.category_name;
""")

con.execute("""
INSERT INTO orders
SELECT
    o.order_id,
    c.customer_unique_id,
    o.order_status,
    CAST(o.order_purchase_timestamp AS TIMESTAMP),
    CAST(o.order_approved_at AS TIMESTAMP),
    CAST(o.order_delivered_carrier_date AS TIMESTAMP),
    CAST(o.order_delivered_customer_date AS TIMESTAMP),
    CAST(o.order_estimated_delivery_date AS TIMESTAMP)
FROM raw_orders o
JOIN raw_customers c USING (customer_id);
""")

con.execute("""
INSERT INTO order_items
SELECT
    order_id,
    order_item_id,
    product_id,
    seller_id,
    CAST(shipping_limit_date AS TIMESTAMP),
    price,
    freight_value,
    discount_rate
FROM raw_order_items;
""")

con.execute("""
INSERT INTO payments
SELECT
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value
FROM raw_order_payments;
""")

# 3. Helper tables used in downstream analytics and ML
con.execute("CREATE TABLE order_reviews AS SELECT * FROM raw_order_reviews;")
con.execute("CREATE TABLE sellers AS SELECT * FROM raw_sellers;")

# 4. Verify row counts
tables = [
    "customers", "categories", "products", "orders",
    "order_items", "payments", "order_reviews", "sellers"
]
print("=== Normalized Tables Loaded ===")
for t in tables:
    cnt = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t:16s} {cnt:>10,} rows")

con.close()
print("\nDatabase layer built successfully.")