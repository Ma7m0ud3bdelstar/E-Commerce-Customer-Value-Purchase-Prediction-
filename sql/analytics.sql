-- Business analytics on the clean database layer.
-- A purchase = an order with status 'delivered'.
-- Revenue = SUM(order_items.price) (already net of discount, freight excluded).

-- name: 00_setup
CREATE OR REPLACE VIEW v_order_value AS
SELECT o.order_id, o.customer_id, o.purchase_ts,
       SUM(i.price)         AS items_value,
       SUM(i.freight_value) AS freight,
       COUNT(*)             AS n_items
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1, 2, 3;

CREATE OR REPLACE VIEW v_order_gaps AS
SELECT customer_id, order_id, purchase_ts,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY purchase_ts) AS order_number,
       date_diff('day',
                 LAG(purchase_ts) OVER (PARTITION BY customer_id ORDER BY purchase_ts),
                 purchase_ts) AS gap_days
FROM v_order_value;

CREATE OR REPLACE VIEW v_product_performance AS
SELECT p.product_id, p.product_name, p.brand,
       COALESCE(cat.category_name, 'Unknown') AS category,
       p.list_price, p.cost,
       COUNT(*)                   AS units,
       SUM(i.price)               AS revenue,
       SUM(i.price - p.cost)      AS profit,
       AVG(i.discount_rate)       AS avg_discount,
       AVG(r.review_score)        AS avg_review
FROM order_items i
JOIN orders o ON o.order_id = i.order_id AND o.order_status = 'delivered'
JOIN products p ON p.product_id = i.product_id
LEFT JOIN categories cat ON cat.category_id = p.category_id
LEFT JOIN order_reviews r ON r.order_id = i.order_id
GROUP BY 1, 2, 3, 4, 5, 6;

-- ======================= 1) CUSTOMER PURCHASE FREQUENCY =======================

-- name: 01_orders_per_customer
-- show: 30
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS n_orders FROM v_order_value GROUP BY 1)
SELECT n_orders, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_customers
FROM per_customer
GROUP BY 1
ORDER BY 1;

-- name: 02_frequency_by_segment
WITH per_customer AS (
    SELECT c.customer_id, c.segment, COUNT(*) AS n_orders, SUM(o.items_value) AS total_spend
    FROM customers c
    JOIN v_order_value o ON o.customer_id = c.customer_id
    GROUP BY 1, 2)
SELECT segment, COUNT(*) AS customers,
       ROUND(AVG(n_orders), 2) AS avg_orders,
       ROUND(AVG(total_spend), 2) AS avg_spend,
       ROUND(100.0 * COUNT(*) FILTER (WHERE n_orders >= 2) / COUNT(*), 1) AS pct_repeat
FROM per_customer
GROUP BY 1
ORDER BY avg_spend DESC;

-- ================================ 2) REVENUE ==================================

-- name: 03_yearly_revenue
WITH y AS (
    SELECT year(purchase_ts) AS year, COUNT(*) AS orders,
           COUNT(DISTINCT customer_id) AS active_customers,
           SUM(items_value) AS revenue, AVG(items_value) AS aov
    FROM v_order_value
    GROUP BY 1)
SELECT year, orders, active_customers, ROUND(revenue, 2) AS revenue, ROUND(aov, 2) AS aov,
       ROUND(100.0 * (revenue / LAG(revenue) OVER (ORDER BY year) - 1), 1) AS revenue_growth_pct
FROM y
ORDER BY year;

-- name: 04_last_12_months
-- show: 12
SELECT date_trunc('month', purchase_ts)::DATE AS month,
       COUNT(*) AS orders, ROUND(SUM(items_value), 2) AS revenue,
       ROUND(AVG(items_value), 2) AS aov
FROM v_order_value
GROUP BY 1
ORDER BY 1 DESC
LIMIT 12;

-- name: 05_revenue_by_category
SELECT category, COUNT(*) AS products, SUM(units) AS units,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS pct_of_revenue,
       ROUND(100.0 * SUM(profit) / SUM(revenue), 1) AS margin_pct,
       ROUND(100 * AVG(avg_discount), 2) AS avg_discount_pct,
       ROUND(AVG(avg_review), 2) AS avg_review
FROM v_product_performance
GROUP BY 1
ORDER BY revenue DESC;

-- name: 06_revenue_by_segment
SELECT c.segment, COUNT(DISTINCT o.customer_id) AS customers, COUNT(*) AS orders,
       ROUND(SUM(o.items_value), 2) AS revenue,
       ROUND(100.0 * SUM(o.items_value) / SUM(SUM(o.items_value)) OVER (), 1) AS pct_revenue,
       ROUND(AVG(o.items_value), 2) AS aov
FROM v_order_value o
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY 1
ORDER BY revenue DESC;

-- name: 07_payment_types
SELECT p.payment_type, COUNT(*) AS payments,
       ROUND(SUM(p.payment_value), 2) AS paid,
       ROUND(100.0 * SUM(p.payment_value) / SUM(SUM(p.payment_value)) OVER (), 1) AS pct_paid,
       ROUND(AVG(p.payment_installments), 2) AS avg_installments
FROM payments p
JOIN orders o ON o.order_id = p.order_id AND o.order_status = 'delivered'
GROUP BY 1
ORDER BY paid DESC;

-- ========================= 3) AVERAGE ORDER VALUE =============================

-- name: 08_aov_summary
SELECT COUNT(*) AS orders,
       ROUND(AVG(items_value), 2) AS aov,
       ROUND(MEDIAN(items_value), 2) AS median_order_value,
       ROUND(quantile_cont(items_value, 0.9), 2) AS p90_order_value,
       ROUND(AVG(n_items), 2) AS avg_items_per_order,
       ROUND(AVG(freight), 2) AS avg_freight
FROM v_order_value;

-- name: 09_aov_by_items_in_order
SELECT n_items, COUNT(*) AS orders, ROUND(AVG(items_value), 2) AS aov
FROM v_order_value
GROUP BY 1
ORDER BY 1;

-- ========================== 4) PRODUCT PERFORMANCE ============================

-- name: 10_top10_products
SELECT product_id, product_name, category, units,
       ROUND(revenue, 2) AS revenue, ROUND(profit, 2) AS profit,
       ROUND(100.0 * profit / revenue, 1) AS margin_pct, ROUND(avg_review, 2) AS avg_review
FROM v_product_performance
ORDER BY revenue DESC
LIMIT 10;

-- name: 11_bottom10_products
SELECT product_id, product_name, category, units,
       ROUND(revenue, 2) AS revenue, ROUND(profit, 2) AS profit,
       ROUND(100.0 * profit / revenue, 1) AS margin_pct, ROUND(avg_review, 2) AS avg_review
FROM v_product_performance
ORDER BY revenue ASC
LIMIT 10;

-- ======================== 5) REPEAT-PURCHASE PATTERNS =========================

-- name: 12_repeat_overall
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS n_orders FROM v_order_value GROUP BY 1)
SELECT COUNT(*) AS customers,
       COUNT(*) FILTER (WHERE n_orders >= 2) AS repeat_customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE n_orders >= 2) / COUNT(*), 1) AS repeat_rate_pct,
       ROUND(AVG(n_orders), 2) AS avg_orders
FROM per_customer;

-- name: 13_days_between_orders
SELECT CASE WHEN gap_days <= 30  THEN '1) 0-30 days'
            WHEN gap_days <= 60  THEN '2) 31-60 days'
            WHEN gap_days <= 90  THEN '3) 61-90 days'
            WHEN gap_days <= 180 THEN '4) 91-180 days'
            WHEN gap_days <= 365 THEN '5) 181-365 days'
            ELSE '6) over 365 days' END AS gap_bucket,
       COUNT(*) AS repeat_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM v_order_gaps
WHERE gap_days IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- name: 14_gap_summary
SELECT ROUND(AVG(gap_days), 1) AS avg_gap_days,
       MEDIAN(gap_days) AS median_gap_days,
       ROUND(quantile_cont(gap_days, 0.9), 1) AS p90_gap_days
FROM v_order_gaps
WHERE gap_days IS NOT NULL;

-- name: 15_second_order_by_first_year
WITH first_order AS (
    SELECT customer_id, purchase_ts AS first_ts FROM v_order_gaps WHERE order_number = 1),
second_order AS (
    SELECT customer_id, gap_days FROM v_order_gaps WHERE order_number = 2)
SELECT year(f.first_ts) AS first_order_year,
       COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE s.gap_days <= 30)  / COUNT(*), 1) AS pct_within_30d,
       ROUND(100.0 * COUNT(*) FILTER (WHERE s.gap_days <= 90)  / COUNT(*), 1) AS pct_within_90d,
       ROUND(100.0 * COUNT(*) FILTER (WHERE s.gap_days <= 180) / COUNT(*), 1) AS pct_within_180d,
       ROUND(100.0 * COUNT(s.customer_id) / COUNT(*), 1) AS pct_ever_second_order
FROM first_order f
LEFT JOIN second_order s ON s.customer_id = f.customer_id
GROUP BY 1
ORDER BY 1;

-- ================================== EXTRAS ====================================

-- name: 16_cancellations_by_year
SELECT year(purchase_ts) AS year, COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 2) AS canceled_pct
FROM orders
GROUP BY 1
ORDER BY 1;

-- name: 99_revenue_check
SELECT ROUND(SUM(items_value), 2) AS total_revenue FROM v_order_value;