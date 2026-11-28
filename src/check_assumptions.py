import duckdb

con = duckdb.connect("data/ecommerce.duckdb", read_only=True)


def show(title, sql):
    print(f"\n--- {title} ---")
    print(con.execute(sql).df().to_string(index=False))


show("1) customer attributes that change across rows of the same unique customer",
     """
     SELECT COUNT(*) AS customers,
            COUNT(*) FILTER (WHERE n_age > 1)     AS varying_age,
            COUNT(*) FILTER (WHERE n_gender > 1)  AS varying_gender,
            COUNT(*) FILTER (WHERE n_city > 1)    AS varying_city,
            COUNT(*) FILTER (WHERE n_state > 1)   AS varying_state,
            COUNT(*) FILTER (WHERE n_segment > 1) AS varying_segment
     FROM (
         SELECT customer_unique_id,
                COUNT(DISTINCT customer_age)     AS n_age,
                COUNT(DISTINCT customer_gender)  AS n_gender,
                COUNT(DISTINCT customer_city)    AS n_city,
                COUNT(DISTINCT customer_state)   AS n_state,
                COUNT(DISTINCT customer_segment) AS n_segment
         FROM raw_customers GROUP BY customer_unique_id)
     """)

show("2) is item price = list price * (1 - discount_rate)?",
     """
     SELECT ROUND(MAX(ABS(i.price / p.price - (1 - i.discount_rate))), 4) AS max_abs_diff,
            COUNT(*) FILTER (WHERE ABS(i.price / p.price - (1 - i.discount_rate)) > 0.01) AS rows_off,
            COUNT(*) AS total_rows
     FROM raw_order_items i JOIN raw_products p ON i.product_id = p.product_id
     """)

show("3) do payments add up to items + freight? (per order)",
     """
     WITH it AS (SELECT order_id, SUM(price) AS items_total, SUM(freight_value) AS freight_total
                 FROM raw_order_items GROUP BY 1),
          pay AS (SELECT order_id, SUM(payment_value) AS paid
                  FROM raw_order_payments GROUP BY 1)
     SELECT COUNT(*) AS orders,
            COUNT(*) FILTER (WHERE ABS(paid - (items_total + freight_total)) <= 0.05) AS paid_eq_items_plus_freight,
            COUNT(*) FILTER (WHERE ABS(paid - items_total) <= 0.05)                   AS paid_eq_items_only,
            ROUND(AVG(paid / (items_total + freight_total)), 4)                       AS avg_paid_to_total_ratio
     FROM it JOIN pay ON it.order_id = pay.order_id
     """)

show("4) NULL delivery dates vs canceled status",
     """
     SELECT COUNT(*) FILTER (WHERE order_status = 'canceled'  AND order_delivered_customer_date IS NULL)     AS canceled_and_null,
            COUNT(*) FILTER (WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL)     AS delivered_but_null,
            COUNT(*) FILTER (WHERE order_status = 'canceled'  AND order_delivered_customer_date IS NOT NULL) AS canceled_but_has_date
     FROM raw_orders
     """)

show("5) canceled orders that still have a review",
     """
     SELECT COUNT(*) AS canceled_with_review
     FROM raw_orders o JOIN raw_order_reviews r ON o.order_id = r.order_id
     WHERE o.order_status = 'canceled'
     """)

con.close()
