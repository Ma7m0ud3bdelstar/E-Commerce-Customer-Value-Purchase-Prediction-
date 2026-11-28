# SQL Analytics: Results and Insights

**Source:** `sql/analytics.sql`, executed by `src/run_analytics.py` on the clean database layer.

**Definitions**

- A *purchase* is an order with status `delivered` (canceled orders are excluded).
- *Revenue* = `SUM(order_items.price)`: already net of discount, freight excluded.
- *Profit* = `price - product cost` (each order item row is one unit).
- Total delivered revenue: **910,610,632.36** (matches the check made when the database was built).

## 1. Customer purchase frequency

- 276,017 customers placed at least one delivered order (3,182 of the 279,199 customers only have canceled orders).
- On average a customer placed **3.38 orders**. The most common counts are 2 orders (21.6% of customers) and 3 orders (20.1%). 17.9% of customers ordered only once; the maximum is 17 orders.
- Customer segment does **not** change frequency: VIP 3.39, Corporate 3.39 and Consumer 3.38 orders per customer, and about 82% of each segment are repeat customers.

## 2. Revenue

| Year | Orders | Active customers | Revenue | AOV | Growth |
|---:|---:|---:|---:|---:|---:|
| 2019 | 107,159 | 88,203 | 105.6M | 985.68 | |
| 2020 | 42,951 | 39,574 | 42.0M | 978.18 | -60.2% |
| 2021 | 43,043 | 39,751 | 41.9M | 973.23 | -0.3% |
| 2022 | 107,502 | 88,203 | 104.9M | 975.67 | +150.4% |
| 2023 | 161,089 | 121,081 | 158.4M | 983.23 | +51.0% |
| 2024 | 214,365 | 147,689 | 209.9M | 979.10 | +32.5% |
| 2025 | 257,639 | 166,217 | 247.9M | 962.28 | +18.1% |

- Revenue fell 60% in 2020, stayed flat in 2021, then recovered strongly. AOV is stable (962 to 986) in every year, so growth comes from the number of orders and active customers.
- **Growth comes from existing customers:** in 2025, 166,217 customers were active but only 19,693 of them placed their first order that year.
- **Seasonality:** November 2025 (59.6M) and December 2025 (41.9M) together make about 41% of the 2025 revenue (101.5M of 247.9M). AOV in those two months is about 1,410 to 1,430, compared with about 860 in regular months. May, July and August have about 26K orders (regular months: about 15K) but a lower AOV (667 to 706).
- **Categories:**

| Category | Revenue | Share | Margin | Avg discount | Avg review |
|---|---:|---:|---:|---:|---:|
| electronics | 675.6M | 74.2% | 18.2% | 0% | 3.82 |
| furniture | 102.3M | 11.2% | 40.7% | 0% | 3.86 |
| fashion | 63.8M | 7.0% | 62.5% | 8% | 4.08 |
| home_goods | 31.8M | 3.5% | 49.2% | 0% | 4.08 |
| auto | 19.9M | 2.2% | 25.7% | 0% | 3.99 |
| toys | 11.8M | 1.3% | 55.3% | 0% | 4.11 |
| books | 5.4M | 0.6% | 39.9% | 0% | 4.10 |

  Electronics is three quarters of revenue but has the lowest margin among the large categories and the lowest average review. Fashion is the only category with discounts.
- **Segments:** Consumer 63.8% of revenue, VIP 18.1% (only 10% of customers, AOV 1,770.69, about twice the others) and Corporate 18.1% (AOV 884.56).
- **Payment types (share of paid value):** credit card 50.7% (average 6.4 installments), PayPal 15.8%, Apple Pay 9.7%, bank transfer 7.7%, voucher 7.5%, debit card 7.2%, boleto 1.2%.

## 3. Average order value

- AOV is **975.22**, the median is 642.72 and the 90th percentile is 2,257.43. Orders have 2.2 items on average.
- Average freight per order is 238.84, about 24.5% of the AOV, which is high compared with real stores.
- AOV grows almost linearly with the number of items, about 443 per item (1 item: 443.18, 2 items: 887.67, 3 items: 1,329.58, 6 items: 2,651.28). Orders with 1 to 3 items are about 93% of all orders.

## 4. Product performance

- The top 10 products by revenue are all electronics: 2,234 to 2,331 units and 4.38M to 4.56M revenue each, with margins between 11.8% and 24.1%.
- The bottom 10 are all books: 570 to 635 units and only 5.8K to 6.8K revenue each (hundreds of times less than the top products).
- Products inside the same category sell almost the same number of units (the top 10 are within 5% of each other). Revenue is therefore driven mainly by the price level of the category, not by the popularity of single products.

## 5. Repeat-purchase patterns

- **82.1%** of customers are repeat customers (226,611 of 276,017).
- **Long repurchase cycle:** the median gap between consecutive orders is **286 days** (mean 452.5, 90th percentile 1,147 days). Only 8.4% of gaps are within 30 days and 20.8% within 90 days; 41.9% of gaps are longer than a year.
- **Second order by first-order year:**

| First-order year | Customers | Within 90 days | Within 180 days | Ever |
|---:|---:|---:|---:|---:|
| 2019 | 88,203 | 8.7% | 15.4% | 93.5% |
| 2020 | 26,607 | 3.8% | 7.4% | 91.7% |
| 2021 | 22,888 | 4.1% | 9.3% | 90.0% |
| 2022 | 44,007 | 9.3% | 18.1% | 87.0% |
| 2023 | 42,785 | 12.3% | 23.7% | 80.2% |
| 2024 | 31,834 | 14.6% | 27.8% | 65.0% |
| 2025 | 19,693 | 13.9% | 23.4% | 30.1% |

  The lower "Ever" values of recent cohorts are caused by **right censoring** (they have had less time to order again), not by worse behaviour.

### Implications for the machine learning step

- "Will the customer order again?" is not a useful target on its own (82% do eventually). The target must be time-bound, for example "orders again within 90 days after a cutoff date".
- Because the typical gap is long (median 286 days), a 90-day window is expected to have a minority of positives. The exact positive rate will be measured when the label is built.
- The data ends on 2025-12-31, so the cutoff must leave the full prediction window before that date.
- A window that includes November and December contains the seasonal peak.

## 6. Cancellations (extra)

- The canceled share is stable between 5.4% and 5.7% from 2019 to 2024, but **9.15% in 2025**. This must be investigated (by month and by day) before choosing the cutoff, because a data cut-off effect at the end of 2025 would distort the label.

## Observations (possible synthetic-data artefacts)

- The average spend of VIP customers is exactly 6,000.00 and their AOV is about twice the other segments.
- Frequency and repeat rate are identical across segments.
- 2019 and 2022 have exactly the same number of active customers (88,203).
- AOV is almost perfectly linear in the number of items.
- Only the fashion category has discounts.

## 7. Update: the 2025 cancellation spike is a data cut-off artefact

The extra check (`src/check_cancellations.py`) shows that the high canceled share in 2025 is caused by the end of the data, not by real cancellations:

- The canceled share is normal in every month of 2025 until October (4.7% to 5.1%) and slightly higher in November (6.8%, similar to November 2024 with 7.1%).
- In **December 2025 it jumps to 31.2%**. Day by day it grows from about 11% on 17 December to **100% on 29, 30 and 31 December**.
- The last recorded delivery is on 2025-12-31 23:59:35, while estimated delivery dates go up to 2026-01-20.
- Conclusion: orders placed in the last weeks of December have no delivery date because the delivery would fall after the end of the data, and they are labelled `canceled`. These are **not real cancellations**.

Consequences:

- December 2025 delivered revenue (41.9M) and the 2025 total (247.9M) are **understated**, so the 2025 growth of +18.1% and the November + December share of about 41% are also affected.
- The order status of orders placed after mid-December 2025 is unreliable.
- **Decision:** the machine learning data (features and labels) uses orders up to **2025-11-30** only. December 2025 is flagged as incomplete in the dashboard.
- In the earlier years the canceled share is about 5% in normal months and about 7% in November and December.
