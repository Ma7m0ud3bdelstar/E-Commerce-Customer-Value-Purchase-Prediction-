-- Query 1: Customer purchase frequency (Top 10 + distribution summary)
SELECT
    customer_id,
    COUNT(*) AS n_orders,
    MIN(purchase_ts) AS first_order,
    MAX(purchase_ts) AS last_order
FROM orders
WHERE order_status <> 'canceled'
GROUP BY 1
ORDER BY n_orders DESC
LIMIT 10;

-- Query 1b: Customer purchase frequency summary
WITH freq AS (
    SELECT customer_id, COUNT(*) AS n_orders
    FROM orders
    WHERE order_status <> 'canceled'
    GROUP BY 1
)
SELECT
    COUNT(*) AS active_customers,
    ROUND(AVG(n_orders), 2) AS avg_orders_per_customer,
    MEDIAN(n_orders) AS median_orders,
    MAX(n_orders) AS max_orders
FROM freq;

-- Query 2a: Monthly revenue (delivered orders)
SELECT
    date_trunc('month', o.purchase_ts) AS month,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(SUM(i.price), 2) AS revenue
FROM orders o
JOIN order_items i USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY 1;

-- Query 2b: Revenue by category (delivered orders)
SELECT
    c.category_name,
    COUNT(DISTINCT o.order_id) AS orders,
    COUNT(*) AS units_sold,
    ROUND(SUM(i.price), 2) AS revenue
FROM order_items i
JOIN orders o USING (order_id)
JOIN products p USING (product_id)
JOIN categories c USING (category_id)
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY revenue DESC;

-- Query 3: Average order value (AOV) & median order value
WITH order_value AS (
    SELECT
        order_id,
        SUM(price + freight_value) AS value
    FROM order_items
    GROUP BY 1
)
SELECT
    ROUND(AVG(value), 2) AS aov,
    ROUND(MEDIAN(value), 2) AS median_order_value
FROM order_value;

-- Query 4: Top 20 products by revenue & review score
SELECT
    i.product_id,
    p.product_name,
    c.category_name,
    COUNT(*) AS units_sold,
    ROUND(SUM(i.price), 2) AS revenue,
    ROUND(AVG(r.review_score), 2) AS avg_review
FROM order_items i
JOIN products p USING (product_id)
LEFT JOIN categories c USING (category_id)
LEFT JOIN order_reviews r USING (order_id)
GROUP BY 1, 2, 3
ORDER BY revenue DESC
LIMIT 20;

-- Query 5: Repeat-purchase rate & median days between orders
WITH o AS (
    SELECT
        customer_id,
        purchase_ts,
        LAG(purchase_ts) OVER (PARTITION BY customer_id ORDER BY purchase_ts) AS prev_ts
    FROM orders
    WHERE order_status <> 'canceled'
)
SELECT
    ROUND(
        COUNT(DISTINCT customer_id) FILTER (WHERE prev_ts IS NOT NULL) * 1.0
        / COUNT(DISTINCT customer_id),
        4
    ) AS repeat_rate,
    MEDIAN(date_diff('day', prev_ts, purchase_ts)) AS median_days_between_orders
FROM o;