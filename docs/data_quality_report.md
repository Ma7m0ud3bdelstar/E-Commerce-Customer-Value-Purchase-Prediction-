# Data Quality Report: Raw Data

Project: E-Commerce Customer Intelligence Platform
Dataset: Kaggle `limjeongeun/synthetic-u-s-e-commerce-dataset-1m-orders` (Version 5, synthetic)
Tool: DuckDB (`src/build_db.py` loads the CSVs, `src/profile_raw.py` runs the checks)
Date of profiling: 2026-11-28

> The dataset is synthetic (generated). Patterns found here may reflect the generator's rules rather than real customer behaviour. This must be stated in the final report.

## 1. Tables overview

| Table | Rows | Columns | Notes |
|---|---:|---:|---|
| customers | 1,000,000 | 9 | One row per order (order-level snapshot); 279,199 distinct `customer_unique_id` |
| orders | 1,000,000 | 8 | One row per order |
| order_items | 2,199,819 | 8 | About 2.2 items per order; includes `discount_rate` |
| order_payments | 1,149,371 | 5 | Some orders have more than one payment |
| order_reviews | 933,748 | 7 | One review per delivered order |
| products | 2,000 | 10 | 7 categories; has `cost` and list `price` |
| sellers | 500 | 8 | |
| geolocation | 11,500 | 5 | Small lookup table (zip prefix, lat/lng, city, state) |

## 2. Completeness (missing values)

- Only two columns contain NULLs, both in `orders`: `order_delivered_carrier_date` and `order_delivered_customer_date` (66,252 rows each, 6.63%).
- 66,252 equals the number of `canceled` orders and the number of orders without a review. The missing values therefore look structural (a canceled order is never shipped, delivered or reviewed). They are not data errors.
- Decision: do not impute these dates. Keep them as NULL and add an `is_delivered` flag. (To be confirmed by an explicit check, see section 6.)
- All other tables have no NULLs.

## 3. Keys and referential integrity

- No duplicate `order_id`, `product_id`, `seller_id`, `review_id`.
- No duplicate composite keys in `order_items` (`order_id`, `order_item_id`) or `order_payments` (`order_id`, `payment_sequential`).
- Zero orphan keys in all six relationships checked: orders to customers, items to orders/products/sellers, payments to orders, reviews to orders.
- Every order has at least one item and at least one payment. 66,252 orders have no review (canceled orders).

## 4. Value and logic checks

- Order status: `delivered` 93.37% (933,748), `canceled` 6.63% (66,252). No other statuses.
- Dates: orders span 2019-01-01 to 2025-12-31. No logic violations (no delivery before purchase, no approval before purchase, no carrier handover before approval).
- Orders per year: 2019: 113,558, 2020: 45,553, 2021: 45,501, 2022: 113,886, 2023: 170,700, 2024: 227,229, 2025: 283,573. There is a clear dip in 2020-2021 followed by steady growth.
- Item prices: min 10.01, mean 446.92, max 1,999.85; no zero or negative prices; freight between 5.06 and 250.29; `discount_rate` between 0 and 0.30 (mean about 0.017).
- Discount: the ratio of item price to product list price ranges from 0.70 to 1.00 (mean 0.983), which matches `1 - discount_rate`. This strongly suggests `order_items.price` is **already net of the discount**. (To be confirmed, see section 6.)
- Products: 2,000 products in 7 categories; `cost` is never greater than list `price`.
- Payments: 7 payment types (credit_card 536,416; paypal 181,278; voucher 123,150; bank_transfer 96,766; apple_pay 92,114; debit_card 91,034; boleto 28,613). No zero or negative values. Installments up to 12, only for credit and debit cards.
- Reviews: score 5: 469,318; 4: 234,499; 3: 68,823; 2: 115,300; 1: 45,808.
- Customers: age 18 to 70 (mean 35.4); gender F 65.1% / M 34.9%; segment Consumer 70.1%, Corporate 20.0%, VIP 10.0%.

## 5. Customer behaviour

- 279,199 real customers (`customer_unique_id`) placed 1,000,000 orders, about 3.58 orders per customer.
- Only 44,507 customers (about 15.9%) ordered once; about 84.1% ordered two or more times. The most common values are 2 and 3 orders.
- Implication: repeat purchase is the norm in this dataset, so "ever ordered again" is not a useful target. The target must be time-bound (for example, "orders again within 90 days after a cutoff date"), and the dataset ends on 2025-12-31, so the cutoff must leave at least 90 days of future data.

## 6. Open items to verify before building the clean schema

1. Are customer attributes (age, gender, city, state, segment) constant across the order-level rows of the same `customer_unique_id`? This decides how the `customers` table is deduplicated.
2. Confirm numerically that `order_items.price` equals list price times `(1 - discount_rate)`.
3. Do per-order payments add up to items plus freight? This decides the revenue definition.
4. Confirm that the NULL delivery dates are exactly the canceled orders, and that canceled orders have no reviews.

## 7. Observations (possible synthetic-data artefacts)

- `boleto` (a Brazilian payment method) appears in a dataset labelled as U.S.
- `debit_card` payments with up to 12 installments.
- The review score distribution is not monotonic (more 2-star than 3-star reviews).
- A strong dip in 2020-2021 order volume.

## 8. Cleaning decisions so far

| Issue | Decision |
|---|---|
| NULL delivery dates on canceled orders | Keep NULL, add `is_delivered` flag, do not impute |
| Order-level `customer_id` | Use `customer_unique_id` as the real customer key |
| Personal-looking columns (`customer_name`, seller contact fields) | Not needed for the analysis; leave them out of the clean tables |
| Canceled orders in revenue and behaviour analysis | Exclude from revenue; decide per analysis for behaviour features |
| Duplicates / orphan keys | None found, no action needed |

## 9. Verification results (src/check_assumptions.py)

All four open items from section 6 are resolved:

1. **Customers:** age, gender, city, state and segment are identical across all order-level rows of the same `customer_unique_id` (0 exceptions among 279,199 customers). Deduplicating customers on `customer_unique_id` is safe.
2. **Discount:** `order_items.price` equals list price x (1 - `discount_rate`) for all 2,199,819 items (max absolute difference 0.0002). The price is already net of the discount and must not be discounted again.
3. **Payments:** for all 1,000,000 orders, total payments equal the items total plus freight (average ratio 1.0000). Payments never equal the items total alone. Canceled orders also have payment rows.
4. **Missing dates:** NULL delivery dates occur exactly on the 66,252 canceled orders (no delivered order has a NULL date, no canceled order has a date). Canceled orders have no reviews.

### Revenue definition used in this project

- **Revenue** = SUM(`order_items.price`) for orders with status `delivered` (net of discount, excluding freight).
- **Freight** is tracked separately. Gross paid amount = items + freight = SUM(`payment_value`).
- Canceled orders are excluded from revenue even though they have payment rows.
