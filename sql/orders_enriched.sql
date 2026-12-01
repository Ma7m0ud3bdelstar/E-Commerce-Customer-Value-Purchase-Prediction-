-- One row per order with item, payment, review, delivery and time attributes.
CREATE OR REPLACE TABLE orders_enriched AS
WITH item_agg AS (
    SELECT i.order_id,
           COUNT(*)                      AS n_items,
           COUNT(DISTINCT i.product_id)  AS n_distinct_products,
           COUNT(DISTINCT p.category_id) AS n_categories,
           SUM(i.price)                  AS items_value,
           SUM(i.freight_value)          AS freight_value,
           SUM(p.list_price - i.price)   AS discount_amount,
           AVG(i.discount_rate)          AS avg_discount_rate,
           SUM(i.price - p.cost)         AS profit,
           MAX(i.price)                  AS max_item_price
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    GROUP BY 1
),
main_cat AS (
    SELECT order_id, category_id AS main_category_id
    FROM (
        SELECT i.order_id, p.category_id,
               ROW_NUMBER() OVER (PARTITION BY i.order_id
                                  ORDER BY SUM(i.price) DESC, p.category_id) AS rn
        FROM order_items i
        JOIN products p ON p.product_id = i.product_id
        GROUP BY 1, 2
    )
    WHERE rn = 1
),
pay AS (
    SELECT order_id,
           COUNT(*)                          AS n_payments,
           SUM(payment_value)                AS total_paid,
           MAX(payment_installments)         AS max_installments,
           BOOL_OR(payment_type = 'voucher') AS used_voucher
    FROM payments
    GROUP BY 1
),
main_pay AS (
    SELECT order_id, payment_type AS main_payment_type
    FROM (
        SELECT order_id, payment_type,
               ROW_NUMBER() OVER (PARTITION BY order_id
                                  ORDER BY payment_value DESC, payment_sequential) AS rn
        FROM payments
    )
    WHERE rn = 1
)
SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    o.is_delivered,
    (o.purchase_ts < TIMESTAMP '2025-12-01')         AS status_reliable,
    o.purchase_ts,
    year(o.purchase_ts)                              AS purchase_year,
    month(o.purchase_ts)                             AS purchase_month,
    isodow(o.purchase_ts)                            AS purchase_dow,
    hour(o.purchase_ts)                              AS purchase_hour,
    (isodow(o.purchase_ts) >= 6)                     AS is_weekend,
    (month(o.purchase_ts) IN (11, 12))               AS is_peak_season,
    ia.n_items, ia.n_distinct_products, ia.n_categories,
    cat.category_name                                AS main_category,
    ia.items_value, ia.freight_value, ia.discount_amount, ia.avg_discount_rate,
    ia.profit, ia.max_item_price,
    pa.n_payments, pa.total_paid, pa.max_installments, pa.used_voucher,
    mp.main_payment_type,
    rv.review_score,
    o.delivered_customer_ts,
    o.estimated_delivery_ts,
    (epoch(o.delivered_customer_ts) - epoch(o.purchase_ts)) / 86400.0         AS delivery_days,
    (epoch(o.delivered_customer_ts) - epoch(o.estimated_delivery_ts)) / 86400.0 AS days_vs_estimate,
    (o.delivered_customer_ts > o.estimated_delivery_ts)                       AS is_late
FROM orders o
JOIN item_agg ia ON ia.order_id = o.order_id
JOIN pay pa      ON pa.order_id = o.order_id
JOIN main_pay mp ON mp.order_id = o.order_id
JOIN main_cat mc ON mc.order_id = o.order_id
LEFT JOIN categories cat ON cat.category_id = mc.main_category_id
LEFT JOIN order_reviews rv ON rv.order_id = o.order_id;