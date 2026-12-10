
from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb


# ==========================================
# Project Configuration
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "data" / "ecommerce.duckdb"
METADATA_PATH = (
    ROOT / "models" / "order_value_regression_metadata.json"
)

DEFAULT_OUTPUT = (
    ROOT / "app" / "data" / "order_features.parquet"
)


# ==========================================
# Model Feature Contract
# ==========================================

with METADATA_PATH.open("r", encoding="utf-8") as file:
    METADATA = json.load(file)

FEATURES = METADATA["features"]

EXPECTED_FEATURES = [
    "n_items",
    "n_categories",
    "weight_g",
    "distance_km",
    "discount_rate",
    "month",
    "dow",
    "hour",
    "is_weekend",
    "same_state",
    "category",
    "segment",
    "state",
    "seller_state",
]

if FEATURES != EXPECTED_FEATURES:
    raise ValueError(
        "Model metadata feature order differs from "
        "the expected serving feature contract."
    )


# ==========================================
# Order-Level Feature Extraction
# ==========================================

SERVING_QUERY = """
WITH geo AS (

    SELECT
        CAST(zip_code_prefix AS VARCHAR) AS zip,
        AVG(geolocation_lat) AS lat,
        AVG(geolocation_lng) AS lng

    FROM source.raw_geolocation
    GROUP BY 1
),

-- Product and item information
item_detail AS (

    SELECT
        i.order_id,
        i.seller_id,
        i.price,
        i.freight_value,
        i.discount_rate,

        p.product_weight_g,
        p.product_category_name,

        s.seller_state,
        CAST(s.seller_zip_code_prefix AS VARCHAR) AS seller_zip

    FROM source.raw_order_items i

    JOIN source.raw_products p
        ON p.product_id = i.product_id

    LEFT JOIN source.raw_sellers s
        ON s.seller_id = i.seller_id
),

-- One row per order for item features
item_agg AS (

    SELECT
        order_id,

        COUNT(*) AS n_items,
        SUM(price) AS price,
        SUM(freight_value) AS freight,
        SUM(product_weight_g) AS weight_g,

        MODE(product_category_name) AS category,
        COUNT(DISTINCT product_category_name) AS n_categories,

        AVG(discount_rate) AS discount_rate

    FROM item_detail
    GROUP BY order_id
),

-- One row per order and seller
seller_rows AS (

    SELECT DISTINCT
        order_id,
        seller_id,
        seller_state,
        seller_zip

    FROM item_detail
    WHERE seller_id IS NOT NULL
),

-- Seller features and average seller coordinates
seller_agg AS (

    SELECT
        sr.order_id,

        MODE(sr.seller_state) AS seller_state,

        AVG(g.lat) AS s_lat,
        AVG(g.lng) AS s_lng

    FROM seller_rows sr

    LEFT JOIN geo g
        ON g.zip = sr.seller_zip

    GROUP BY sr.order_id
),

-- Join order, customer, item and geography data
base AS (

    SELECT
        CAST(o.order_id AS VARCHAR) AS order_id,

        CAST(
            o.order_purchase_timestamp AS TIMESTAMP
        ) AS purchase_ts,

        CAST(o.order_status AS VARCHAR) AS order_status,

        c.customer_state AS state,
        c.customer_segment AS segment,

        it.n_items,
        it.n_categories,
        it.price,
        it.freight,
        it.weight_g,
        it.category,
        it.discount_rate,

        sa.seller_state,

        cg.lat,
        cg.lng,

        sa.s_lat,
        sa.s_lng

    FROM source.raw_orders o

    JOIN source.raw_customers c
        ON c.customer_id = o.customer_id

    LEFT JOIN item_agg it
        ON it.order_id = o.order_id

    LEFT JOIN seller_agg sa
        ON sa.order_id = o.order_id

    LEFT JOIN geo cg
        ON cg.zip = CAST(c.customer_zip_code_prefix AS VARCHAR)

),

-- Match the training deduplication step
deduplicated AS (

    SELECT *
    FROM base

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY order_id
        ORDER BY purchase_ts NULLS LAST
    ) = 1
),

-- Match training cleaning rules
cleaned AS (

    SELECT
        *,

        LOWER(TRIM(order_status)) AS order_status_clean,

        TRIM(CAST(state AS VARCHAR)) AS state_clean,
        TRIM(CAST(segment AS VARCHAR)) AS segment_clean,
        TRIM(CAST(seller_state AS VARCHAR)) AS seller_state_clean,

        LOWER(TRIM(CAST(category AS VARCHAR))) AS category_clean,

        CASE
            WHEN price <= 0 THEN NULL
            ELSE price
        END AS price_clean,

        CASE
            WHEN freight <= 0 THEN NULL
            ELSE freight
        END AS freight_clean,

        CASE
            WHEN weight_g <= 0 THEN NULL
            ELSE weight_g
        END AS weight_clean

    FROM deduplicated
),

-- Match the training state-level coordinate imputation
coordinates AS (

    SELECT
        *,

        CASE
            WHEN state_clean IS NULL THEN lat
            ELSE COALESCE(
                lat,
                AVG(lat) OVER (PARTITION BY state_clean)
            )
        END AS lat_filled,

        CASE
            WHEN state_clean IS NULL THEN lng
            ELSE COALESCE(
                lng,
                AVG(lng) OVER (PARTITION BY state_clean)
            )
        END AS lng_filled,

        CASE
            WHEN state_clean IS NULL THEN s_lat
            ELSE COALESCE(
                s_lat,
                AVG(s_lat) OVER (PARTITION BY state_clean)
            )
        END AS s_lat_filled,

        CASE
            WHEN state_clean IS NULL THEN s_lng
            ELSE COALESCE(
                s_lng,
                AVG(s_lng) OVER (PARTITION BY state_clean)
            )
        END AS s_lng_filled

    FROM cleaned
),

-- Derive the model features
features AS (

    SELECT
        order_id,
        purchase_ts,

        price_clean + freight_clean AS order_value,

        n_items,
        n_categories,
        weight_clean AS weight_g,

        CASE
            WHEN lat_filled IS NULL
              OR lng_filled IS NULL
              OR s_lat_filled IS NULL
              OR s_lng_filled IS NULL
            THEN NULL

            ELSE
                2 * 6371.0 * ASIN(SQRT(

                    POWER(
                        SIN(
                            (
                                RADIANS(s_lat_filled)
                                - RADIANS(lat_filled)
                            ) / 2
                        ),
                        2
                    )

                    +

                    COS(RADIANS(lat_filled))
                    * COS(RADIANS(s_lat_filled))

                    * POWER(
                        SIN(
                            (
                                RADIANS(s_lng_filled)
                                - RADIANS(lng_filled)
                            ) / 2
                        ),
                        2
                    )
                ))
        END AS distance_km,

        discount_rate,

        CAST(
            EXTRACT(MONTH FROM purchase_ts)
            AS INTEGER
        ) AS month,

        CAST(
            EXTRACT(ISODOW FROM purchase_ts) - 1
            AS INTEGER
        ) AS dow,

        CAST(
            EXTRACT(HOUR FROM purchase_ts)
            AS INTEGER
        ) AS hour,

        CASE
            WHEN EXTRACT(ISODOW FROM purchase_ts) - 1 >= 5
            THEN 1
            ELSE 0
        END AS is_weekend,

        CASE
            WHEN state_clean = seller_state_clean
            THEN 1
            ELSE 0
        END AS same_state,

        COALESCE(category_clean, 'unknown') AS category,

        COALESCE(segment_clean, 'nan') AS segment,
        COALESCE(state_clean, 'nan') AS state,
        COALESCE(seller_state_clean, 'nan') AS seller_state,

        order_status_clean

    FROM coordinates
)

-- Match the regression training population
SELECT
    order_id,
    purchase_ts,
    order_value,

    n_items,
    n_categories,
    weight_g,
    distance_km,
    discount_rate,
    month,
    dow,
    hour,
    is_weekend,
    same_state,

    category,
    segment,
    state,
    seller_state

FROM features

WHERE
    order_value IS NOT NULL
    AND COALESCE(
        NOT STARTS_WITH(order_status_clean, 'cancel'),
        TRUE
    )
"""


# ==========================================
# Serving Dataset Builder
# ==========================================

def build_serving_dataset(
    output_path: Path = DEFAULT_OUTPUT,
    limit: int | None = None,
    overwrite: bool = False,
) -> None:

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"DuckDB database not found: {DB_PATH}"
        )

    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if limit is not None and limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    if output_path.exists():
        if not overwrite:
            raise FileExistsError(
                f"Output already exists: {output_path}. "
                "Use --overwrite to replace it."
            )

        output_path.unlink()

    con = duckdb.connect()

    try:
        db_path = DB_PATH.as_posix().replace("'", "''")

        con.execute(
            f"ATTACH '{db_path}' AS source (READ_ONLY)"
        )

        query = SERVING_QUERY

        if limit is not None:
            query = (
                f"SELECT * FROM ({SERVING_QUERY}) AS serving "
                f"LIMIT {int(limit)}"
            )

        output_sql_path = (
            output_path.as_posix().replace("'", "''")
        )

        copy_sql = f"""
            COPY ({query})
            TO '{output_sql_path}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """

        print("Building serving dataset...")
        print("Source database:", DB_PATH)
        print("Output:", output_path)

        con.execute(copy_sql)

        # Verify the generated Parquet file
        stats = con.execute(
            """
            SELECT
                COUNT(*) AS total_rows,
                COUNT(DISTINCT order_id) AS unique_orders,
                COUNT(*) - COUNT(DISTINCT order_id) AS duplicates,
                COUNT(*) FILTER (
                    WHERE order_value IS NULL OR order_value <= 0
                ) AS invalid_targets
            FROM read_parquet(?)
            """,
            [str(output_path)],
        ).fetchone()

        schema = con.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(output_path)],
        ).fetchdf()

        actual_features = [
            col for col in schema["column_name"].tolist()
            if col in FEATURES
        ]

        if actual_features != FEATURES:
            raise ValueError(
                "Serving feature order does not match model metadata.\n"
                f"Expected: {FEATURES}\n"
                f"Actual: {actual_features}"
            )

        rows, unique_orders, duplicates, invalid_targets = stats

        print("\n=== SERVING DATASET VALIDATION ===")
        print("Total rows:", f"{rows:,}")
        print("Unique orders:", f"{unique_orders:,}")
        print("Duplicate orders:", f"{duplicates:,}")
        print("Invalid targets:", f"{invalid_targets:,}")
        print("Feature count:", len(actual_features))
        print("Feature order matches model metadata: PASS")

        print("\n=== OUTPUT SCHEMA ===")
        print(schema.to_string(index=False))

        print("\nOutput size (MB):", round(
            output_path.stat().st_size / (1024 * 1024), 2
        ))

    finally:
        con.close()


# ==========================================
# Command Line Interface
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Build the Order-Value Serving Dataset."
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Build only the first N rows for testing.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output Parquet path.",
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace the output file if it already exists.",
    )

    args = parser.parse_args()

    build_serving_dataset(
        output_path=args.output,
        limit=args.limit,
        overwrite=args.overwrite,
    )
