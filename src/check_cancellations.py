import duckdb

con = duckdb.connect("data/ecommerce.duckdb", read_only=True)


def show(title, sql):
    print(f"\n--- {title} ---")
    print(con.execute(sql).df().to_string(index=False))


show("canceled share by month (since 2024-07)", """
    SELECT date_trunc('month', purchase_ts)::DATE AS month,
           COUNT(*) AS orders,
           COUNT(*) FILTER (WHERE order_status = 'canceled') AS canceled,
           ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS canceled_pct
    FROM orders
    WHERE purchase_ts >= DATE '2024-07-01'
    GROUP BY 1 ORDER BY 1
""")

show("canceled share by day (from 2025-12-17)", """
    SELECT purchase_ts::DATE AS day,
           COUNT(*) AS orders,
           ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS canceled_pct
    FROM orders
    WHERE purchase_ts >= DATE '2025-12-17'
    GROUP BY 1 ORDER BY 1
""")

show("latest dates in the data", """
    SELECT MAX(purchase_ts) AS last_purchase,
           MAX(delivered_customer_ts) AS last_delivery,
           MAX(estimated_delivery_ts) AS last_estimated_delivery
    FROM orders
""")

con.close()