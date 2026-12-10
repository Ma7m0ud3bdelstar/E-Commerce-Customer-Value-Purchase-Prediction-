

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
import plotly.express as px


# ==========================================
# Project Root Configuration
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================
# Project Imports
# ==========================================

from app.database import (
    get_order_summary,
    get_monthly_metrics,
    get_category_metrics,
    get_state_metrics,
    get_recent_orders,
)

from src.predict import predict_order_value

from src.predict import predict_order_value


# ==========================================
# Page Configuration
# ==========================================

st.set_page_config(
    page_title="E-Commerce Intelligence",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# Styling
# ==========================================

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        [data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.06);
            padding: 16px;
            border-radius: 10px;
            border: 1px solid rgba(128, 128, 128, 0.15);
        }

        h1, h2, h3 {
            font-weight: 650;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# Cached Data Access
# ==========================================

@st.cache_data(ttl=300)
def load_summary():
    return get_order_summary()


@st.cache_data(ttl=300)
def load_monthly_metrics():
    return get_monthly_metrics()


@st.cache_data(ttl=300)
def load_category_metrics():
    return get_category_metrics()


@st.cache_data(ttl=300)
def load_state_metrics():
    return get_state_metrics()


@st.cache_data(ttl=300)
def load_recent_orders():
    return get_recent_orders(10)


# ==========================================
# Header
# ==========================================

st.title("🛒 E-Commerce Intelligence")

st.markdown(
    """
    Order-Value Prediction & Business Analytics

    Explore order performance, sales trends, product categories,
    geographic performance, and machine learning predictions.
    """
)

st.divider()


# ==========================================
# Load Dashboard Data
# ==========================================

try:
    summary = load_summary()
    monthly = load_monthly_metrics()
    categories = load_category_metrics()
    states = load_state_metrics()
    recent_orders = load_recent_orders()

except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")

    st.info(
        "Check that app/data/order_features.parquet "
        "exists and is accessible."
    )

    st.stop()


# ==========================================
# Sidebar
# ==========================================

with st.sidebar:

    st.title("Navigation")

    page = st.radio(
        "Select Section",
        [
            "Overview",
            "Sales Analytics",
            "Category Analysis",
            "Geographic Analysis",
            "Order Value Prediction",
        ],
    )

    st.divider()

    st.caption("E-Commerce Intelligence")
    st.caption("Powered by DuckDB, MLflow and Streamlit")

    if st.button(
        "Refresh Dashboard",
        width="stretch",
    ):
        st.cache_data.clear()
        st.rerun()


# ==========================================
# Helper Functions
# ==========================================

def render_metrics():

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Orders",
        f"{summary['total_orders']:,.0f}",
    )

    c2.metric(
        "Total Order Value",
        f"{summary['total_order_value']:,.2f}",
    )

    c3.metric(
        "Average Order Value",
        f"{summary['avg_order_value']:,.2f}",
    )

    c4.metric(
        "Median Order Value",
        f"{summary['median_order_value']:,.2f}",
    )


def render_monthly_chart():

    fig = px.line(
        monthly,
        x="month",
        y="total_orders",
        markers=True,
        title="Monthly Order Volume",
        labels={
            "month": "Month",
            "total_orders": "Total Orders",
        },
        template="plotly_white",
    )

    fig.update_layout(
        hovermode="x unified",
        height=400,
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )


# ==========================================
# PAGE 1: Overview
# ==========================================

if page == "Overview":

    st.header("Business Overview")

    render_metrics()

    st.divider()

    st.subheader("Monthly Performance")

    render_monthly_chart()

    st.divider()

    st.subheader("Recent Orders")

    st.dataframe(
        recent_orders,
        width="stretch",
        hide_index=True,
    )


# ==========================================
# PAGE 2: Sales Analytics
# ==========================================

elif page == "Sales Analytics":

    st.header("Sales Analytics")

    render_metrics()

    st.divider()

    st.subheader("Monthly Revenue")

    revenue_fig = px.area(
        monthly,
        x="month",
        y="total_revenue",
        title="Monthly Order Value",
        labels={
            "month": "Month",
            "total_revenue": "Order Value",
        },
        template="plotly_white",
    )

    revenue_fig.update_layout(
        height=420,
    )

    st.plotly_chart(
        revenue_fig,
        width="stretch",
    )

    st.subheader("Average Order Value Over Time")

    aov_fig = px.line(
        monthly,
        x="month",
        y="avg_order_value",
        markers=True,
        labels={
            "month": "Month",
            "avg_order_value": "Average Order Value",
        },
        template="plotly_white",
    )

    aov_fig.update_layout(
        height=400,
    )

    st.plotly_chart(
        aov_fig,
        width="stretch",
    )

    st.subheader("Monthly Data")

    st.dataframe(
        monthly,
        width="stretch",
        hide_index=True,
    )


# ==========================================
# PAGE 3: Category Analysis
# ==========================================

elif page == "Category Analysis":

    st.header("Product Category Analysis")

    c1, c2 = st.columns(2)

    with c1:

        fig = px.bar(
            categories.sort_values("total_orders"),
            x="total_orders",
            y="category",
            orientation="h",
            title="Orders by Category",
            labels={
                "total_orders": "Total Orders",
                "category": "Category",
            },
            template="plotly_white",
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with c2:

        fig = px.pie(
            categories,
            names="category",
            values="total_revenue",
            hole=0.45,
            title="Revenue Distribution by Category",
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.subheader("Category Performance")

    st.dataframe(
        categories,
        width="stretch",
        hide_index=True,
        column_config={
            "total_revenue": st.column_config.NumberColumn(
                "Total Order Value",
                format="%.2f",
            ),
            "avg_order_value": st.column_config.NumberColumn(
                "Average Order Value",
                format="%.2f",
            ),
        },
    )


# ==========================================
# PAGE 4: Geographic Analysis
# ==========================================

elif page == "Geographic Analysis":

    st.header("Geographic Performance")

    fig = px.bar(
        states.sort_values("total_revenue"),
        x="total_revenue",
        y="state",
        orientation="h",
        title="Total Order Value by State",
        labels={
            "total_revenue": "Total Order Value",
            "state": "State",
        },
        template="plotly_white",
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )

    fig = px.scatter(
        states,
        x="total_orders",
        y="avg_order_value",
        size="total_revenue",
        color="state",
        hover_name="state",
        title="Order Volume vs Average Order Value",
        labels={
            "total_orders": "Total Orders",
            "avg_order_value": "Average Order Value",
        },
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )

    st.subheader("State Performance")

    st.dataframe(
        states,
        width="stretch",
        hide_index=True,
    )


# ==========================================
# PAGE 5: Order Value Prediction
# ==========================================

elif page == "Order Value Prediction":

    st.header("Order Value Prediction")

    st.markdown(
        """
        Enter the order characteristics below to estimate
        its monetary value using the trained Random Forest model.
        """
    )

    st.info(
        "The prediction uses the existing 14 model features. "
        "No retraining is performed."
    )

    # --------------------------------------
    # Prediction Form
    # --------------------------------------

    with st.form("prediction_form"):

        st.subheader("Order Characteristics")

        col1, col2 = st.columns(2)

        with col1:

            n_items = st.number_input(
                "Number of Items",
                min_value=1,
                max_value=6,
                value=2,
                step=1,
            )

            n_categories = st.number_input(
                "Number of Categories",
                min_value=1,
                max_value=6,
                value=1,
                step=1,
                help="Must not exceed the number of items.",
            )

            weight_g = st.number_input(
                "Total Weight (g)",
                min_value=100.0,
                max_value=155803.0,
                value=4117.0,
                step=100.0,
            )

            distance_km = st.number_input(
                "Delivery Distance (km)",
                min_value=0.0,
                max_value=5000.0,
                value=1754.88,
                step=10.0,
            )

            discount_rate = st.number_input(
                "Discount Rate",
                min_value=0.0,
                max_value=0.30,
                value=0.0,
                step=0.01,
                format="%.2f",
            )

        with col2:

            category = st.selectbox(
                "Product Category",
                [
                    "electronics",
                    "fashion",
                    "home_goods",
                    "toys",
                    "furniture",
                    "books",
                    "auto",
                ],
            )

            segment = st.selectbox(
                "Customer Segment",
                [
                    "Consumer",
                    "Corporate",
                    "VIP",
                ],
            )

            states_options = [
                "CA",
                "TX",
                "FL",
                "NY",
                "PA",
                "IL",
                "GA",
                "CO",
                "WA",
                "AZ",
            ]

            state = st.selectbox(
                "Customer State",
                states_options,
            )

            seller_state = st.selectbox(
                "Seller State",
                states_options,
            )

        st.divider()

        st.subheader("Purchase Time")

        time1, time2, time3 = st.columns(3)

        with time1:

            month = st.selectbox(
                "Month",
                list(range(1, 13)),
            )

        with time2:

            days = [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ]

            selected_day = st.selectbox(
                "Day of Week",
                days,
            )

            dow = days.index(selected_day)

        with time3:

            hour = st.selectbox(
                "Purchase Hour",
                list(range(24)),
                index=16,
            )

        submitted = st.form_submit_button(
            "Predict Order Value",
            width="stretch",
            type="primary",
        )

    # --------------------------------------
    # Prediction Execution
    # --------------------------------------

    if submitted:

        # Validate item/category relationship
        if int(n_categories) > int(n_items):

            st.error(
                "Number of Categories cannot exceed "
                "Number of Items."
            )

        else:

            # Derived features
            is_weekend = int(dow >= 5)
            same_state = int(state == seller_state)

            # Exact model input structure
            order = {
                "n_items": int(n_items),
                "n_categories": int(n_categories),
                "weight_g": float(weight_g),
                "distance_km": float(distance_km),
                "discount_rate": float(discount_rate),
                "month": int(month),
                "dow": int(dow),
                "hour": int(hour),
                "is_weekend": is_weekend,
                "same_state": same_state,
                "category": category,
                "segment": segment,
                "state": state,
                "seller_state": seller_state,
            }

            try:

                with st.spinner("Generating prediction..."):

                    prediction = predict_order_value(order)

                st.success(
                    "Prediction generated successfully."
                )

                st.metric(
                    "Predicted Order Value",
                    f"{prediction:,.2f}",
                )

                with st.expander("View Model Input Features"):

                    st.json(order)

            except Exception as exc:

                st.error(
                    f"Prediction failed: {exc}"
                )


# ==========================================
# Footer
# ==========================================

st.divider()

st.caption(
    "E-Commerce Intelligence | "
    "DuckDB · Streamlit · Plotly · MLflow · Scikit-learn"
)
