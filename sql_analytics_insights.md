# SQL Analytics Insights (Task 5)

> **Dataset Note:** All metrics below are computed from the normalized DuckDB tables (`data/ecommerce.duckdb`) built from the synthetic US-based Olist-style e-commerce dataset (`2019-01-01` to `2025-12-31`).

---

## 1. Customer Purchase Frequency

| Metric | Value |
| :--- | ---: |
| Active (Non-Canceled) Customers | 276,017 |
| Average Orders per Customer | 3.38 |
| Median Orders per Customer | 3.00 |
| Maximum Orders by a Single Customer | 17 |

**Key Insights:**
* Customer engagement is broad and sustained: the typical active customer places **3 orders**, and the distribution is fairly balanced between the mean (3.38) and median (3.0).
* The top 10 customers placed between **15 and 17 orders** each, remaining active across multi-year spans (2019–2025), which reflects strong long-term retention rather than one-off purchasing.

---

## 2. Monthly & Category Revenue (Delivered Orders)

### Monthly Trends & Seasonality
* **Multi-Year Trajectory:** Monthly revenue experienced a sharp contraction during **2020–2021** (baseline ~2.1M USD/month), followed by steady year-over-year expansion from **2022 through 2025** (reaching a ~13M USD/month non-peak baseline in 2025).
* **Strong Q4 Seasonality:** Every year features a **3x–4x revenue surge in November and December**, peaking at **59.62M USD** across 42,228 delivered orders in **November 2025**.
* **Secondary Peaks:** Consistent mid-year bumps appear every **May, July, and August**, roughly 1.3x–1.5x above surrounding baseline months.

### Revenue by Category

| Category | Delivered Orders | Units Sold | Revenue (USD) | Share of Revenue |
| :--- | ---: | ---: | ---: | ---: |
| `electronics` | 469,466 | 636,233 | 675,627,245.10 | 74.2% |
| `furniture` | 170,479 | 184,558 | 102,301,066.30 | 11.2% |
| `fashion` | 357,636 | 446,008 | 63,796,005.21 | 7.0% |
| `home_goods` | 260,447 | 295,559 | 31,772,024.51 | 3.5% |
| `auto` | 71,467 | 73,712 | 19,875,727.54 | 2.2% |
| `toys` | 205,526 | 234,241 | 11,840,771.83 | 1.3% |
| `books` | 169,845 | 183,776 | 5,397,791.87 | 0.6% |
| **Total** | — | **2,054,087** | **910,610,632.36** | **100.0%** |

**Key Insights:**
* **`electronics` dominates revenue** at **675.6M USD (74.2%)**, making it the primary driver of top-line performance.
* **`fashion` and `home_goods` drive high order volume** (357k and 260k orders, respectively) at lower unit prices, whereas **`furniture`** generates the second-highest revenue (102.3M USD) from fewer, higher-ticket orders.

---

## 3. Average Order Value (AOV)

| Metric | Value (USD) |
| :--- | ---: |
| Average Order Value (AOV) | 1,222.18 |
| Median Order Value | 923.75 |

**Key Insights:**
* The **298.43 USD gap** between the mean and median confirms a **right-skewed order value distribution**, pulled upward by high-ticket electronics, furniture, and multi-item baskets.
* Because of this skew, reporting both mean and median AOV (and winsorizing extreme values in Task 6) is important for reliable downstream modeling.

---

## 4. Product Performance (Top 20 Products)

**Key Insights:**
* **100% of the top 20 revenue-generating products belong to `electronics`** (headphones, smartwatches, monitors, tablets, cameras, and Bluetooth speakers).
* Revenue among the top 20 is tightly grouped between **4.47M USD and 4.94M USD**, led by **Nimbus Headphones M767** (4.94M USD across 2,478 units).
* **Moderate Customer Satisfaction:** Average review scores across all top 20 bestsellers sit in a narrow band between **3.71 and 3.85 out of 5**, indicating consistent demand but clear headroom to improve product quality, packaging, or delivery experience.

---

## 5. Repeat-Purchase Patterns & ML Implications

| Metric | Value |
| :--- | ---: |
| Repeat-Purchase Rate | 82.1% (`0.821`) |
| Median Days Between Orders | 286.0 days (~9.5 months) |

**Key Insights:**
* **High Lifetime Retention, Long Purchase Cycle:** Over four-fifths of active customers (**82.1%**) return for at least a second purchase, but the median gap between consecutive orders is **286 days**.
* **Implication for Task 10 (ML Modeling):** While the lifetime repeat rate is high, the ~9.5-month inter-purchase interval means a **90-day repeat-purchase horizon (`label_repeat_90d`)** after the cutoff date will yield a realistic, non-trivial classification target without suffering from near-100% positive class saturation.