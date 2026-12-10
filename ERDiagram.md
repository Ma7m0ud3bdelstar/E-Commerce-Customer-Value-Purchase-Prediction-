erDiagram
    customers ||--o{ orders : places
    categories ||--o{ products : classifies
    orders ||--|{ order_items : contains
    products ||--o{ order_items : included_in
    orders ||--|{ payments : paid_by
    orders ||--o| order_reviews : reviewed_by
    sellers ||--o{ order_items : fulfills

    customers {
        varchar customer_id PK
        varchar customer_name
        varchar customer_gender
        int customer_age
        int zip_code_prefix
        varchar city
        varchar state
        varchar customer_segment
    }
    categories {
        int category_id PK
        varchar category_name UK
    }
    products {
        varchar product_id PK
        int category_id FK
        varchar product_name
        varchar product_brand
        double cost
        double price
    }
    orders {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        timestamp purchase_ts
        timestamp delivered_ts
        timestamp estimated_ts
    }
    order_items {
        varchar order_id PK,FK
        int order_item_id PK
        varchar product_id FK
        varchar seller_id
        double price
        double freight_value
        double discount_rate
    }
    payments {
        varchar order_id PK,FK
        int payment_sequential PK
        varchar payment_type
        int payment_installments
        double payment_value
    }