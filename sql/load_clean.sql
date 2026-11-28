INSERT INTO customers (customer_id, gender, age, zip_code_prefix, city, state, segment)
SELECT customer_unique_id,
       ANY_VALUE(customer_gender),
       ANY_VALUE(customer_age),
       ANY_VALUE(customer_zip_code_prefix),
       ANY_VALUE(customer_city),
       ANY_VALUE(customer_state),
       ANY_VALUE(customer_segment)
FROM raw_customers
GROUP BY customer_unique_id;

INSERT INTO categories (category_id, category_name)
SELECT ROW_NUMBER() OVER (ORDER BY product_category_name), product_category_name
FROM (SELECT DISTINCT product_category_name
      FROM raw_products
      WHERE product_category_name IS NOT NULL);

INSERT INTO products (product_id, category_id, product_name, brand, weight_g,
                      length_cm, height_cm, width_cm, cost, list_price)
SELECT p.product_id, c.category_id, p.product_name, p.product_brand, p.product_weight_g,
       p.product_length_cm, p.product_height_cm, p.product_width_cm, p.cost, p.price
FROM raw_products p
LEFT JOIN categories c ON p.product_category_name = c.category_name;

INSERT INTO sellers (seller_id, company_name, zip_code_prefix, city, state)
SELECT seller_id, seller_company_name, seller_zip_code_prefix, seller_city, seller_state
FROM raw_sellers;

INSERT INTO orders (order_id, customer_id, order_status, purchase_ts, approved_ts,
                    delivered_carrier_ts, delivered_customer_ts, estimated_delivery_ts, is_delivered)
SELECT o.order_id, c.customer_unique_id, o.order_status, o.order_purchase_timestamp,
       o.order_approved_at, o.order_delivered_carrier_date, o.order_delivered_customer_date,
       o.order_estimated_delivery_date, o.order_delivered_customer_date IS NOT NULL
FROM raw_orders o
JOIN raw_customers c ON o.customer_id = c.customer_id;

INSERT INTO order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_ts,
                         price, freight_value, discount_rate)
SELECT order_id, order_item_id, product_id, seller_id, shipping_limit_date,
       price, freight_value, discount_rate
FROM raw_order_items;

INSERT INTO payments (order_id, payment_sequential, payment_type, payment_installments, payment_value)
SELECT order_id, payment_sequential, payment_type, payment_installments, payment_value
FROM raw_order_payments;

INSERT INTO order_reviews (review_id, order_id, review_score, created_ts, answered_ts)
SELECT review_id, order_id, review_score, review_creation_date, review_answer_timestamp
FROM raw_order_reviews;

INSERT INTO geolocation (zip_code_prefix, lat, lng, city, state)
SELECT zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state
FROM raw_geolocation;