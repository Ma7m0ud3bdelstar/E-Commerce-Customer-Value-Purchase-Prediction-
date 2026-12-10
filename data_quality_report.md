# Data Quality Report

## 1. Dataset Overview
* **Nature of Data:** Synthetic e-commerce dataset modeled on the Olist schema (US cities/states, 1,000,000 orders spanning `2019-01-01` to `2025-12-31`). Because the data is synthetically generated, downstream ML results may reflect generator rules rather than real-world customer behavior.
* **Total Volume:** 8 raw CSV tables loaded into `data/ecommerce.duckdb` (`raw_*` tables).

| Raw Table | Row Count | Columns | Null Columns |
| :--- | ---: | ---: | :--- |
| `raw_customers` | 1,000,000 | 9 | None (0%) |
| `raw_geolocation` | 11,500 | 5 | None (0%) |
| `raw_order_items` | 2,199,819 | 8 | None (0%) |
| `raw_order_payments` | 1,149,371 | 5 | None (0%) |
| `raw_order_reviews` | 933,748 | 7 | None (0%) |
| `raw_orders` | 1,000,000 | 8 | `order_delivered_carrier_date` (6.63%), `order_delivered_customer_date` (6.63%) |
| `raw_products` | 2,000 | 10 | None (0%) |
| `raw_sellers` | 500 | 8 | None (0%) |

---

## 2. Key Uniqueness & Granularity
* **`raw_orders`:** `0` duplicate `order_id` values.
* **`raw_customers`:** `1,000,000` distinct `customer_id` values (one per order), mapping to **`279,199` distinct `customer_unique_id`** values. Deduplicating on `customer_unique_id` is mandatory in Task 4 so repeat purchases are tracked accurately.
* **`raw_products`:** `0` duplicate `product_id` values (2,000 products across 7 categories).
* **`raw_sellers`:** `0` duplicate `seller_id` values (500 sellers).

---

## 3. Referential Integrity (Orphan Keys)
All five foreign-key relationships passed with **0 orphan records**:
* `raw_order_items.order_id -> raw_orders.order_id`: 0 orphans
* `raw_order_items.product_id -> raw_products.product_id`: 0 orphans
* `raw_orders.customer_id -> raw_customers.customer_id`: 0 orphans
* `raw_order_payments.order_id -> raw_orders.order_id`: 0 orphans
* `raw_order_reviews.order_id -> raw_orders.order_id`: 0 orphans

---

## 4. Missing Values & Order Statuses
* **Order Status Distribution:**
  * `delivered`: `933,748` (93.37%)
  * `canceled`: `66,252` (6.63%)
* **Legitimate Missing Values:** The `6.63%` null rate in `order_delivered_carrier_date` and `order_delivered_customer_date` matches the `66,252` canceled orders exactly. Similarly, `raw_order_reviews` has `933,748` rows (matching delivered orders).
* **Treatment Decision:** Keep delivery date nulls as `NULL` / `NaT` and add an `is_delivered` binary flag during Task 6 cleaning.

---

## 5. Value Ranges & Anomaly Checks
* **Prices & Freight (`raw_order_items`):** `0` non-positive prices (`$10.01` to `$1,999.85`), `0` negative freight values (`$5.06` to `$250.29`), `discount_rate` ranges from `0.0` to `0.3`.
* **Payments (`raw_order_payments`):** `0` non-positive payments (`$15.55` to `$11,054.52`), `payment_installments` ranges from `1` to `12`, across 7 payment types (`apple_pay` through `voucher`).
* **Reviews (`raw_order_reviews`):** `review_score` ranges cleanly from `1` to `5`.
* **Additional Columns Available:** Compared to standard Olist, this dataset includes `customer_age`, `customer_gender`, `customer_segment`, `discount_rate`, `product_brand`, `product_name`, and `cost`, which will be preserved in the relational schema for downstream analytics and modeling.