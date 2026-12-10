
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


# ==========================================
# Database Connection
# ==========================================

def get_connection() -> duckdb.DuckDBPyConnection:
    """
    Create an in-memory DuckDB connection
    with a view over the serving Parquet file.
    """

    if not SERVING_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Serving dataset not found: {SERVING_DATA_PATH}"
        )

    con = duckdb.connect(database=":memory:")

    parquet_path = (
        SERVING_DATA_PATH.as_posix().replace("'", "''")
    )

    con.execute(
        f"""
        CREATE VIEW order_features AS
        SELECT *
        FROM read_parquet('{parquet_path}')
        """
    )

    return con


# ==========================================
# Order Summary
# ==========================================

def get_order_summary() -> dict:
    """
    Return overall order statistics.
    """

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
    """
    Return monthly order and revenue statistics.
    """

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
    """
    Return order statistics by product category.
    """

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
# Geographic Analytics
# ==========================================

def get_state_metrics() -> pd.DataFrame:
    """
    Return order statistics by customer state.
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
# Recent Orders
# ==========================================

def get_recent_orders(limit: int = 100) -> pd.DataFrame:
    """
    Return the most recent orders.

    Limit is restricted to avoid loading
    unnecessarily large datasets into memory.
    """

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
    """
    Return only the 14 model features.

    Identifiers, timestamps and actual target
    are deliberately excluded.
    """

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
