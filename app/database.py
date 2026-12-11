
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd


# ==========================================
# Configuration
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SERVING_DATA_PATH = (
    PROJECT_ROOT / "app" / "data" / "order_features.parquet"
)

URBAN_DATA_PATH = (
    PROJECT_ROOT / "app" / "data" / "urban_delivery_features.parquet"
)


# ==========================================
# Database Connections
# ==========================================

def _create_parquet_connection(
    parquet_path: Path,
    view_name: str
) -> duckdb.DuckDBPyConnection:

    if not parquet_path.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {parquet_path}"
        )

    con = duckdb.connect(database=":memory:")

    safe_path = (
        parquet_path.as_posix().replace("'", "''")
    )

    con.execute(
        f"""
        CREATE VIEW {view_name} AS
        SELECT *
        FROM read_parquet('{safe_path}')
        """
    )

    return con


def get_connection() -> duckdb.DuckDBPyConnection:
    """
    Connection to the original serving dataset.
    """

    return _create_parquet_connection(
        SERVING_DATA_PATH,
        "order_features"
    )


def get_urban_connection() -> duckdb.DuckDBPyConnection:
    """
    Independent connection to urban delivery dataset.
    """

    return _create_parquet_connection(
        URBAN_DATA_PATH,
        "urban_delivery"
    )


# ==========================================
# Order Summary
# ==========================================

def get_order_summary() -> dict:
    con = get_connection()

    try:
        result = con.execute("""
            SELECT
                COUNT(*) AS total_orders,
                SUM(order_value) AS total_order_value,
                AVG(order_value) AS avg_order_value,
                MEDIAN(order_value) AS median_order_value,
                MIN(order_value) AS min_order_value,
                MAX(order_value) AS max_order_value
            FROM order_features
        """).fetchdf()

        return result.iloc[0].to_dict()

    finally:
        con.close()


# ==========================================
# Monthly Analytics
# ==========================================

def get_monthly_metrics() -> pd.DataFrame:
    con = get_connection()

    try:
        return con.execute("""
            SELECT
                DATE_TRUNC('month', purchase_ts) AS month,
                COUNT(*) AS total_orders,
                SUM(order_value) AS total_revenue,
                AVG(order_value) AS avg_order_value
            FROM order_features
            GROUP BY 1
            ORDER BY 1
        """).fetchdf()

    finally:
        con.close()


# ==========================================
# Category Analytics
# ==========================================

def get_category_metrics() -> pd.DataFrame:
    con = get_connection()

    try:
        return con.execute("""
            SELECT
                category,
                COUNT(*) AS total_orders,
                SUM(order_value) AS total_revenue,
                AVG(order_value) AS avg_order_value
            FROM order_features
            GROUP BY category
            ORDER BY total_revenue DESC
        """).fetchdf()

    finally:
        con.close()



# ==========================================
# Product Analytics
# ==========================================

# Product analytics functions will be added here.

def get_product_summary():
    con = duckdb.connect()
    try:
        products_path = (PROJECT_ROOT / "data" / "raw" / "products.csv").as_posix()
        items_path = (PROJECT_ROOT / "data" / "raw" / "order_items.csv").as_posix()
        orders_path = (PROJECT_ROOT / "data" / "raw" / "orders.csv").as_posix()

        query = """
            SELECT
                COUNT(DISTINCT oi.product_id) AS products_sold,
                COUNT(*) AS units_sold,
                SUM(oi.price) AS total_revenue,
                SUM(oi.price - p.cost) AS gross_product_profit,
                SUM(oi.price - p.cost) / NULLIF(SUM(oi.price), 0) * 100
                    AS gross_margin_pct
            FROM read_csv_auto(?) oi
            JOIN read_csv_auto(?) o
                ON oi.order_id = o.order_id
            JOIN read_csv_auto(?) p
                ON oi.product_id = p.product_id
            WHERE o.order_status = 'delivered'
        """

        return con.execute(
            query,
            [items_path, orders_path, products_path]
        ).df()

    finally:
        con.close()


def get_product_metrics():
    con = duckdb.connect()
    try:
        products_path = (PROJECT_ROOT / "data" / "raw" / "products.csv").as_posix()
        items_path = (PROJECT_ROOT / "data" / "raw" / "order_items.csv").as_posix()
        orders_path = (PROJECT_ROOT / "data" / "raw" / "orders.csv").as_posix()

        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.product_category_name AS category,
                p.product_brand AS brand,
                p.price AS catalog_price,
                p.cost,
                COUNT(*) AS units_sold,
                COUNT(DISTINCT oi.order_id) AS orders_count,
                SUM(oi.price) AS revenue,
                SUM(oi.price - p.cost) AS gross_profit,
                AVG(oi.price) AS avg_selling_price,
                SUM(oi.price - p.cost) /
                    NULLIF(SUM(oi.price), 0) * 100 AS gross_margin_pct
            FROM read_csv_auto(?) oi
            JOIN read_csv_auto(?) o
                ON oi.order_id = o.order_id
            JOIN read_csv_auto(?) p
                ON oi.product_id = p.product_id
            WHERE o.order_status = 'delivered'
            GROUP BY
                p.product_id,
                p.product_name,
                p.product_category_name,
                p.product_brand,
                p.price,
                p.cost
        """

        return con.execute(
            query,
            [items_path, orders_path, products_path]
        ).df()

    finally:
        con.close()


def get_product_category_metrics() -> pd.DataFrame:
    products = get_product_metrics()

    return (
        products.groupby("category", as_index=False)
        .agg(
            products_count=("product_id", "nunique"),
            units_sold=("units_sold", "sum"),
            orders_count=("orders_count", "sum"),
            revenue=("revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .assign(
            gross_margin_pct=lambda df:
                df["gross_profit"] / df["revenue"] * 100
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )


def get_product_brand_metrics() -> pd.DataFrame:
    products = get_product_metrics()

    return (
        products.groupby("brand", as_index=False)
        .agg(
            products_count=("product_id", "nunique"),
            units_sold=("units_sold", "sum"),
            orders_count=("orders_count", "sum"),
            revenue=("revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .assign(
            gross_margin_pct=lambda df:
                df["gross_profit"] / df["revenue"] * 100
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )


def get_monthly_product_metrics() -> pd.DataFrame:
    con = duckdb.connect()

    try:
        products_path = (
            PROJECT_ROOT / "data" / "raw" / "products.csv"
        ).as_posix()

        items_path = (
            PROJECT_ROOT / "data" / "raw" / "order_items.csv"
        ).as_posix()

        orders_path = (
            PROJECT_ROOT / "data" / "raw" / "orders.csv"
        ).as_posix()

        return con.execute("""
            SELECT
                DATE_TRUNC(
                    'month',
                    o.order_purchase_timestamp
                ) AS month,

                COUNT(*) AS units_sold,

                COUNT(DISTINCT oi.order_id) AS orders_count,

                SUM(oi.price) AS revenue,

                SUM(oi.price - p.cost) AS gross_profit

            FROM read_csv_auto(?) oi

            JOIN read_csv_auto(?) o
                ON oi.order_id = o.order_id

            JOIN read_csv_auto(?) p
                ON oi.product_id = p.product_id

            WHERE o.order_status = 'delivered'

            GROUP BY 1
            ORDER BY 1
        """, [items_path, orders_path, products_path]).fetchdf()

    finally:
        con.close()


# ==========================================
# Original Geographic Analytics
# ==========================================

def get_state_metrics() -> pd.DataFrame:
    """
    Original state metrics used by existing dashboard charts.
    """

    con = get_connection()

    try:
        return con.execute("""
            SELECT
                state,
                COUNT(*) AS total_orders,
                SUM(order_value) AS total_revenue,
                AVG(order_value) AS avg_order_value
            FROM order_features
            GROUP BY state
            ORDER BY total_revenue DESC
        """).fetchdf()

    finally:
        con.close()


# ==========================================
# Urban Delivery Summary
# ==========================================

def get_urban_summary() -> dict:
    con = get_urban_connection()

    try:
        result = con.execute("""
            SELECT
                COUNT(*) AS total_orders,

                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,

                COUNT(*) FILTER (
                    WHERE canceled = 1
                ) AS canceled_orders,

                COUNT(*) FILTER (
                    WHERE late = 1
                ) AS late_orders,

                AVG(late) FILTER (
                    WHERE is_delivered
                ) AS late_rate,

                AVG(canceled) AS cancellation_rate,

                AVG(delay_days) FILTER (
                    WHERE is_delivered
                ) AS avg_delay_days,

                AVG(primary_seller_distance_km)
                    AS avg_primary_distance_km,

                AVG(weighted_avg_seller_distance_km)
                    AS avg_weighted_distance_km

            FROM urban_delivery
        """).fetchdf()

        return result.iloc[0].to_dict()

    finally:
        con.close()


# ==========================================
# State Delivery Metrics
# ==========================================

def get_state_delivery_metrics() -> pd.DataFrame:
    con = get_urban_connection()

    try:
        return con.execute("""
            SELECT
                customer_state AS state,

                COUNT(*) AS total_orders,

                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,

                COUNT(*) FILTER (
                    WHERE canceled = 1
                ) AS canceled_orders,

                COUNT(*) FILTER (
                    WHERE late = 1
                ) AS late_orders,

                SUM(order_value) AS total_revenue,

                AVG(order_value) AS avg_order_value,

                AVG(late) FILTER (
                    WHERE is_delivered
                ) AS late_rate,

                AVG(canceled) AS cancellation_rate,

                AVG(primary_seller_distance_km)
                    AS avg_distance_km

            FROM urban_delivery
            GROUP BY customer_state
            ORDER BY total_orders DESC
        """).fetchdf()

        return result

    finally:
        con.close()


# ==========================================
# City Delivery Metrics
# ==========================================

def get_city_delivery_metrics() -> pd.DataFrame:
    con = get_urban_connection()

    try:
        return con.execute("""
            SELECT
                customer_state AS state,
                customer_city AS city,

                COUNT(*) AS total_orders,

                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,

                COUNT(*) FILTER (
                    WHERE late = 1
                ) AS late_orders,

                COUNT(*) FILTER (
                    WHERE canceled = 1
                ) AS canceled_orders,

                AVG(late) FILTER (
                    WHERE is_delivered
                ) AS late_rate,

                AVG(canceled) AS cancellation_rate,

                AVG(order_value) AS avg_order_value,

                AVG(primary_seller_distance_km)
                    AS avg_distance_km

            FROM urban_delivery
            GROUP BY customer_state, customer_city
            ORDER BY total_orders DESC
        """).fetchdf()

        return result

    finally:
        con.close()


# ==========================================
# ZIP Delivery Metrics
# ==========================================

def get_zip_delivery_metrics() -> pd.DataFrame:
    con = get_urban_connection()

    try:
        return con.execute("""
            SELECT
                customer_zip AS zip_code,
                customer_city AS city,
                customer_state AS state,

                AVG(customer_lat) AS latitude,
                AVG(customer_lng) AS longitude,

                COUNT(*) AS total_orders,

                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,

                COUNT(*) FILTER (
                    WHERE late = 1
                ) AS late_orders,

                AVG(late) FILTER (
                    WHERE is_delivered
                ) AS late_rate,

                AVG(canceled) AS cancellation_rate,

                AVG(order_value) AS avg_order_value

            FROM urban_delivery
            GROUP BY
                customer_zip,
                customer_city,
                customer_state

            ORDER BY total_orders DESC
        """).fetchdf()

        return result

    finally:
        con.close()


# ==========================================
# Delivery Hotspots
# ==========================================

def get_delivery_hotspots(
    min_delivered: int = 30
) -> pd.DataFrame:

    if not isinstance(min_delivered, int) or isinstance(min_delivered, bool):
        raise TypeError("min_delivered must be an integer.")

    if min_delivered < 1:
        raise ValueError("min_delivered must be positive.")

    con = get_urban_connection()

    try:
        return con.execute("""
            WITH zip_metrics AS (
                SELECT
                    customer_zip AS zip_code,
                    customer_city AS city,
                    customer_state AS state,

                    AVG(customer_lat) AS latitude,
                    AVG(customer_lng) AS longitude,

                    COUNT(*) FILTER (
                        WHERE is_delivered
                    ) AS delivered_orders,

                    SUM(
                        CASE WHEN late = 1 THEN 1 ELSE 0 END
                    ) AS late_orders,

                    AVG(late) FILTER (
                        WHERE is_delivered
                    ) AS late_rate

                FROM urban_delivery
                GROUP BY
                    customer_zip,
                    customer_city,
                    customer_state
            ),

            national_rate AS (
                SELECT
                    AVG(late) FILTER (
                        WHERE is_delivered
                    ) AS baseline_rate
                FROM urban_delivery
            ),

            scored AS (
                SELECT
                    z.*,
                    n.baseline_rate,

                    (
                        z.late_rate - n.baseline_rate
                    ) / NULLIF(
                        SQRT(
                            n.baseline_rate *
                            (1 - n.baseline_rate) /
                            z.delivered_orders
                        ),
                        0
                    ) AS z_score

                FROM zip_metrics z
                CROSS JOIN national_rate n

                WHERE z.delivered_orders >= ?
            )

            SELECT
                *,
                CASE
                    WHEN z_score > 2 THEN TRUE
                    ELSE FALSE
                END AS is_hotspot

            FROM scored

            ORDER BY z_score DESC
        """, [min_delivered]).fetchdf()

    finally:
        con.close()


# ==========================================
# Recent Orders
# ==========================================

def get_recent_orders(limit: int = 100) -> pd.DataFrame:

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise TypeError("Limit must be an integer.")

    if not 1 <= limit <= 10000:
        raise ValueError("Limit must be between 1 and 10000.")

    con = get_connection()

    try:
        return con.execute("""
            SELECT
                order_id,
                purchase_ts,
                category,
                state,
                n_items,
                order_value
            FROM order_features
            ORDER BY purchase_ts DESC
            LIMIT ?
        """, [limit]).fetchdf()

    finally:
        con.close()


# ==========================================
# Prediction Features
# ==========================================

def get_prediction_features(limit: int = 1000) -> pd.DataFrame:

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise TypeError("Limit must be an integer.")

    if not 1 <= limit <= 10000:
        raise ValueError("Limit must be between 1 and 10000.")

    features = [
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

    columns = ", ".join(f'"{column}"' for column in features)

    con = get_connection()

    try:
        return con.execute(
            f"""
            SELECT {columns}
            FROM order_features
            ORDER BY purchase_ts DESC
            LIMIT ?
            """,
            [limit]
        ).fetchdf()

    finally:
        con.close()
