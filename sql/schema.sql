-- Clean database layer (DuckDB). The order of the statements matters because of foreign keys.
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_reviews;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS geolocation;

CREATE TABLE customers (
    customer_id      VARCHAR PRIMARY KEY,   -- equals customer_unique_id in the raw file
    gender           VARCHAR,
    age              INTEGER,
    zip_code_prefix  INTEGER,
    city             VARCHAR,
    state            VARCHAR,
    segment          VARCHAR
);

CREATE TABLE categories (
    category_id    INTEGER PRIMARY KEY,
    category_name  VARCHAR NOT NULL UNIQUE
);

CREATE TABLE products (
    product_id    VARCHAR PRIMARY KEY,
    category_id   INTEGER REFERENCES categories (category_id),
    product_name  VARCHAR,
    brand         VARCHAR,
    weight_g      INTEGER,
    length_cm     INTEGER,
    height_cm     INTEGER,
    width_cm      INTEGER,
    cost          DOUBLE,
    list_price    DOUBLE
);

CREATE TABLE sellers (
    seller_id        VARCHAR PRIMARY KEY,
    company_name     VARCHAR,
    zip_code_prefix  INTEGER,
    city             VARCHAR,
    state            VARCHAR
);

CREATE TABLE orders (
    order_id               VARCHAR PRIMARY KEY,
    customer_id            VARCHAR NOT NULL REFERENCES customers (customer_id),
    order_status           VARCHAR NOT NULL,
    purchase_ts            TIMESTAMP NOT NULL,
    approved_ts            TIMESTAMP,
    delivered_carrier_ts   TIMESTAMP,
    delivered_customer_ts  TIMESTAMP,
    estimated_delivery_ts  TIMESTAMP,
    is_delivered           BOOLEAN NOT NULL
);

CREATE TABLE order_items (
    order_id           VARCHAR NOT NULL REFERENCES orders (order_id),
    order_item_id      INTEGER NOT NULL,
    product_id         VARCHAR NOT NULL REFERENCES products (product_id),
    seller_id          VARCHAR NOT NULL REFERENCES sellers (seller_id),
    shipping_limit_ts  TIMESTAMP,
    price              DOUBLE NOT NULL,   -- already net of the discount
    freight_value      DOUBLE NOT NULL,
    discount_rate      DOUBLE NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE payments (
    order_id              VARCHAR NOT NULL REFERENCES orders (order_id),
    payment_sequential    INTEGER NOT NULL,
    payment_type          VARCHAR NOT NULL,
    payment_installments  INTEGER NOT NULL,
    payment_value         DOUBLE NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE order_reviews (
    review_id     VARCHAR PRIMARY KEY,
    order_id      VARCHAR NOT NULL REFERENCES orders (order_id),
    review_score  INTEGER NOT NULL,
    created_ts    TIMESTAMP,
    answered_ts   TIMESTAMP
);

CREATE TABLE geolocation (
    zip_code_prefix  INTEGER,
    lat              DOUBLE,
    lng              DOUBLE,
    city             VARCHAR,
    state            VARCHAR
);