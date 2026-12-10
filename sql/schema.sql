-- Drop tables in reverse foreign-key order for clean re-runs
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS order_reviews;
DROP TABLE IF EXISTS sellers;

CREATE TABLE customers (
    customer_id VARCHAR PRIMARY KEY,          -- deduplicated customer_unique_id
    customer_name VARCHAR,
    customer_gender VARCHAR,
    customer_age INTEGER,
    zip_code_prefix INTEGER,
    city VARCHAR,
    state VARCHAR,
    customer_segment VARCHAR
);

CREATE TABLE categories (
    category_id INTEGER PRIMARY KEY,
    category_name VARCHAR UNIQUE
);

CREATE TABLE products (
    product_id VARCHAR PRIMARY KEY,
    category_id INTEGER REFERENCES categories(category_id),
    product_name VARCHAR,
    product_brand VARCHAR,
    weight_g INTEGER,
    length_cm INTEGER,
    height_cm INTEGER,
    width_cm INTEGER,
    cost DOUBLE,
    price DOUBLE
);

CREATE TABLE orders (
    order_id VARCHAR PRIMARY KEY,
    customer_id VARCHAR REFERENCES customers(customer_id),
    order_status VARCHAR,
    purchase_ts TIMESTAMP,
    approved_ts TIMESTAMP,
    delivered_carrier_ts TIMESTAMP,
    delivered_ts TIMESTAMP,
    estimated_ts TIMESTAMP
);

CREATE TABLE order_items (
    order_id VARCHAR REFERENCES orders(order_id),
    order_item_id INTEGER,
    product_id VARCHAR REFERENCES products(product_id),
    seller_id VARCHAR,
    shipping_limit_ts TIMESTAMP,
    price DOUBLE,
    freight_value DOUBLE,
    discount_rate DOUBLE,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE payments (
    order_id VARCHAR REFERENCES orders(order_id),
    payment_sequential INTEGER,
    payment_type VARCHAR,
    payment_installments INTEGER,
    payment_value DOUBLE,
    PRIMARY KEY (order_id, payment_sequential)
);