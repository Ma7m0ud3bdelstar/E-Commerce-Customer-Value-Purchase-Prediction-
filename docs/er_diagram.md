# Database Design (ER Diagram)

Clean database layer built by `sql/schema.sql` and `sql/load_clean.sql` (DuckDB file `data/ecommerce.duckdb`).

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|{ PAYMENTS : "paid by"
    ORDERS ||--o| ORDER_REVIEWS : "reviewed in"
    PRODUCTS ||--o{ ORDER_ITEMS : "appears in"
    SELLERS ||--o{ ORDER_ITEMS : sells
    CATEGORIES ||--o{ PRODUCTS : groups

    CUSTOMERS {
        varchar customer_id PK "real customer (customer_unique_id)"
        varchar gender
        int age
        int zip_code_prefix
        varchar city
        varchar state
        varchar segment
    }
    ORDERS {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        timestamp purchase_ts
        timestamp approved_ts
        timestamp delivered_carrier_ts
        timestamp delivered_customer_ts "NULL for canceled orders"
        timestamp estimated_delivery_ts
        boolean is_delivered
    }
    ORDER_ITEMS {
        varchar order_id PK, FK
        int order_item_id PK
        varchar product_id FK
        varchar seller_id FK
        timestamp shipping_limit_ts
        double price "already net of discount"
        double freight_value
        double discount_rate
    }
    PAYMENTS {
        varchar order_id PK, FK
        int payment_sequential PK
        varchar payment_type
        int payment_installments
        double payment_value "items + freight"
    }
    ORDER_REVIEWS {
        varchar review_id PK
        varchar order_id FK
        int review_score
        timestamp created_ts
        timestamp answered_ts
    }
    PRODUCTS {
        varchar product_id PK
        int category_id FK
        varchar product_name
        varchar brand
        int weight_g
        int length_cm
        int height_cm
        int width_cm
        double cost
        double list_price
    }
    CATEGORIES {
        int category_id PK
        varchar category_name
    }
    SELLERS {
        varchar seller_id PK
        varchar company_name
        int zip_code_prefix
        varchar city
        varchar state
    }
    GEOLOCATION {
        int zip_code_prefix "lookup by zip prefix, no foreign key"
        double lat
        double lng
        varchar city
        varchar state
    }
```

## Notes

- **Customer key:** the raw `customers.csv` has one row per order (`customer_id`). The clean `customers` table has one row per real customer, using `customer_unique_id` as the key (279,199 customers).
- **Revenue:** `order_items.price` is already net of the discount. Revenue = `SUM(price)` for orders with status `delivered`. Payments equal items plus freight.
- **Categories:** built from the product category names (7 categories); the raw data has no categories table.
- **Removed columns:** personal-looking fields (`customer_name`, seller contact names and ages) and review comment text are not needed for the analysis and are not loaded.
- **Row counts:** customers 279,199; orders 1,000,000; order_items 2,199,819; payments 1,149,371; order_reviews 933,748; products 2,000; sellers 500; categories 7; geolocation 11,500.
