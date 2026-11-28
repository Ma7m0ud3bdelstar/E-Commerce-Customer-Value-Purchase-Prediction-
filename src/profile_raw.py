import duckdb
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 50)

con = duckdb.connect("data/ecommerce.duckdb", read_only=True)
TABLES = ["customers", "geolocation", "order_items", "order_payments",
          "order_reviews", "orders", "products", "sellers"]


def show(title, sql):
    print(f"\n--- {title} ---")
    print(con.execute(sql).df().to_string(index=False))


def scalar(sql):
    return con.execute(sql).fetchone()[0]


# ------------------------------------------------------------ 1) NULLs
print("\n########## 1) NULLs (only columns that have nulls) ##########")
for t in TABLES:
    total = scalar(f"SELECT COUNT(*) FROM raw_{t}")
    rows = []
    for r in con.execute(f"DESCRIBE raw_{t}").fetchall():
        c = r[0]
        n = scalar(f"SELECT COUNT(*) FROM raw_{t} WHERE {c} IS NULL")
        if n:
            rows.append((c, n, round(100 * n / total, 2)))
    print(f"\n{t} ({total:,} rows): " + ("no nulls" if not rows else ""))
    for c, n, pct in rows:
        print(f"   {c:35s} {n:>10,}  ({pct}%)")

# ------------------------------------------------------------ 2) KEYS
print("\n########## 2) KEYS / DUPLICATES ##########")
show("orders: duplicate order_id",
     "SELECT COUNT(*) - COUNT(DISTINCT order_id) AS dups FROM raw_orders")
show("customers: rows vs distinct ids",
     "SELECT COUNT(*) AS n_rows, COUNT(DISTINCT customer_id) AS distinct_customer_id, "
     "COUNT(DISTINCT customer_unique_id) AS distinct_unique_id FROM raw_customers")
show("products: duplicate product_id",
     "SELECT COUNT(*) - COUNT(DISTINCT product_id) AS dups FROM raw_products")
show("sellers: duplicate seller_id",
     "SELECT COUNT(*) - COUNT(DISTINCT seller_id) AS dups FROM raw_sellers")
show("order_items: duplicated (order_id, order_item_id)",
     "SELECT COUNT(*) AS dup_keys FROM (SELECT 1 FROM raw_order_items "
     "GROUP BY order_id, order_item_id HAVING COUNT(*) > 1)")
show("order_payments: duplicated (order_id, payment_sequential)",
     "SELECT COUNT(*) AS dup_keys FROM (SELECT 1 FROM raw_order_payments "
     "GROUP BY order_id, payment_sequential HAVING COUNT(*) > 1)")
show("order_reviews: duplicates",
     "SELECT COUNT(*) - COUNT(DISTINCT review_id) AS dup_review_id, "
     "COUNT(*) - COUNT(DISTINCT order_id) AS extra_reviews_per_order FROM raw_order_reviews")

# ------------------------------------------------------------ 3) ORPHANS
print("\n########## 3) ORPHAN KEYS (expect 0) ##########")
ORPHANS = {
    "orders -> customers": "SELECT COUNT(*) FROM raw_orders o LEFT JOIN raw_customers c "
                           "ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL",
    "order_items -> orders": "SELECT COUNT(*) FROM raw_order_items i LEFT JOIN raw_orders o "
                             "ON i.order_id = o.order_id WHERE o.order_id IS NULL",
    "order_items -> products": "SELECT COUNT(*) FROM raw_order_items i LEFT JOIN raw_products p "
                               "ON i.product_id = p.product_id WHERE p.product_id IS NULL",
    "order_items -> sellers": "SELECT COUNT(*) FROM raw_order_items i LEFT JOIN raw_sellers s "
                              "ON i.seller_id = s.seller_id WHERE s.seller_id IS NULL",
    "payments -> orders": "SELECT COUNT(*) FROM raw_order_payments p LEFT JOIN raw_orders o "
                          "ON p.order_id = o.order_id WHERE o.order_id IS NULL",
    "reviews -> orders": "SELECT COUNT(*) FROM raw_order_reviews r LEFT JOIN raw_orders o "
                         "ON r.order_id = o.order_id WHERE o.order_id IS NULL",
}
for name, sql in ORPHANS.items():
    print(f"{name:28s} {scalar(sql):>10,}")

print("\n########## 3b) COVERAGE ##########")
COVERAGE = {
    "orders without items": "SELECT COUNT(*) FROM raw_orders o WHERE NOT EXISTS "
                            "(SELECT 1 FROM raw_order_items i WHERE i.order_id = o.order_id)",
    "orders without payments": "SELECT COUNT(*) FROM raw_orders o WHERE NOT EXISTS "
                               "(SELECT 1 FROM raw_order_payments p WHERE p.order_id = o.order_id)",
    "orders without reviews": "SELECT COUNT(*) FROM raw_orders o WHERE NOT EXISTS "
                              "(SELECT 1 FROM raw_order_reviews r WHERE r.order_id = o.order_id)",
}
for name, sql in COVERAGE.items():
    print(f"{name:28s} {scalar(sql):>10,}")

# ------------------------------------------------------------ 4) VALUES
print("\n########## 4) VALUE CHECKS ##########")
show("order_status",
     "SELECT order_status, COUNT(*) AS n, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct "
     "FROM raw_orders GROUP BY 1 ORDER BY 2 DESC")
show("orders per year",
     "SELECT date_trunc('year', order_purchase_timestamp) AS year, COUNT(*) AS orders "
     "FROM raw_orders GROUP BY 1 ORDER BY 1")
show("purchase date range",
     "SELECT MIN(order_purchase_timestamp) AS first_purchase, "
     "MAX(order_purchase_timestamp) AS last_purchase FROM raw_orders")
show("date logic problems",
     "SELECT COUNT(*) FILTER (WHERE order_delivered_customer_date < order_purchase_timestamp) AS delivered_before_purchase, "
     "COUNT(*) FILTER (WHERE order_approved_at < order_purchase_timestamp) AS approved_before_purchase, "
     "COUNT(*) FILTER (WHERE order_delivered_carrier_date < order_approved_at) AS carrier_before_approval "
     "FROM raw_orders")
show("order_items numeric ranges",
     "SELECT MIN(price) AS min_price, ROUND(AVG(price), 2) AS avg_price, MAX(price) AS max_price, "
     "MIN(freight_value) AS min_freight, MAX(freight_value) AS max_freight, "
     "MIN(discount_rate) AS min_disc, MAX(discount_rate) AS max_disc, "
     "COUNT(*) FILTER (WHERE price <= 0) AS price_le_0, "
     "COUNT(*) FILTER (WHERE freight_value < 0) AS freight_lt_0 FROM raw_order_items")
show("item price vs product list price (is discount already applied?)",
     "SELECT ROUND(MIN(i.price / p.price), 3) AS min_ratio, ROUND(AVG(i.price / p.price), 3) AS avg_ratio, "
     "ROUND(MAX(i.price / p.price), 3) AS max_ratio, ROUND(AVG(i.discount_rate), 3) AS avg_discount "
     "FROM raw_order_items i JOIN raw_products p ON i.product_id = p.product_id WHERE p.price > 0")
show("products",
     "SELECT COUNT(DISTINCT product_category_name) AS n_categories, "
     "COUNT(*) FILTER (WHERE cost > price) AS cost_gt_price, "
     "MIN(price) AS min_price, MAX(price) AS max_price FROM raw_products")
show("payments by type",
     "SELECT payment_type, COUNT(*) AS n, MIN(payment_value) AS min_val, MAX(payment_value) AS max_val, "
     "MAX(payment_installments) AS max_installments, "
     "COUNT(*) FILTER (WHERE payment_value <= 0) AS value_le_0 "
     "FROM raw_order_payments GROUP BY 1 ORDER BY 2 DESC")
show("review_score",
     "SELECT review_score, COUNT(*) AS n FROM raw_order_reviews GROUP BY 1 ORDER BY 1")
show("customer age",
     "SELECT MIN(customer_age) AS min_age, ROUND(AVG(customer_age), 1) AS avg_age, "
     "MAX(customer_age) AS max_age FROM raw_customers")
show("customer_segment",
     "SELECT customer_segment, COUNT(*) AS n FROM raw_customers GROUP BY 1 ORDER BY 2 DESC")
show("customer_gender",
     "SELECT customer_gender, COUNT(*) AS n FROM raw_customers GROUP BY 1 ORDER BY 2 DESC")

# ------------------------------------------------------------ 5) REPEAT BEHAVIOUR
print("\n########## 5) ORDERS PER REAL CUSTOMER ##########")
show("distribution of orders per customer_unique_id (first 15 values)",
     "SELECT n_orders, COUNT(*) AS customers FROM ("
     "SELECT c.customer_unique_id, COUNT(*) AS n_orders FROM raw_orders o "
     "JOIN raw_customers c ON o.customer_id = c.customer_id GROUP BY 1) "
     "GROUP BY 1 ORDER BY 1 LIMIT 15")

con.close()