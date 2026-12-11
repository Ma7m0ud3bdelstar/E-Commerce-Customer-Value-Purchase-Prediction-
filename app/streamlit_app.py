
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
    get_urban_summary,
    get_state_delivery_metrics,
    get_city_delivery_metrics,
    get_zip_delivery_metrics,
    get_delivery_hotspots,
    get_product_summary,
    get_product_metrics,
    get_product_category_metrics,
    get_product_brand_metrics,
    get_monthly_product_metrics,
)

from src.predict import (
    predict_order_value,
    predict_high_value_order,
)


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


@st.cache_data(ttl=300)
def load_urban_summary():
    return get_urban_summary()


@st.cache_data(ttl=300)
def load_state_delivery_metrics():
    return get_state_delivery_metrics()


@st.cache_data(ttl=300)
def load_city_delivery_metrics():
    return get_city_delivery_metrics()


@st.cache_data(ttl=300)
def load_zip_delivery_metrics():
    return get_zip_delivery_metrics()


@st.cache_data(ttl=300)
def load_delivery_hotspots():
    return get_delivery_hotspots()


@st.cache_data(ttl=300)
def load_product_summary():
    return get_product_summary()


@st.cache_data(ttl=300)
def load_product_metrics():
    return get_product_metrics()


@st.cache_data(ttl=300)
def load_product_category_metrics():
    return get_product_category_metrics()


@st.cache_data(ttl=300)
def load_product_brand_metrics():
    return get_product_brand_metrics()


@st.cache_data(ttl=300)
def load_monthly_product_metrics():
    return get_monthly_product_metrics()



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
            "Product Analysis",
            "Geographic Analysis",
            "Order Prediction",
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

    # --------------------------------------
    # Prepare Monthly Data
    # --------------------------------------

    monthly_sales = monthly.sort_values("month").copy()

    monthly_sales["revenue_growth"] = (
        monthly_sales["total_revenue"].pct_change() * 100
    )

    # --------------------------------------
    # Sales KPIs
    # --------------------------------------

    st.subheader("Sales Performance Overview")

    best_month = monthly_sales.loc[
        monthly_sales["total_revenue"].idxmax()
    ]

    avg_monthly_revenue = monthly_sales["total_revenue"].mean()

    growth_values = monthly_sales["revenue_growth"].dropna()

    latest_growth = (
        growth_values.iloc[-1]
        if not growth_values.empty
        else None
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Sales",
        f"{summary['total_order_value']:,.2f}",
    )

    c2.metric(
        "Average Monthly Sales",
        f"{avg_monthly_revenue:,.2f}",
    )

    c3.metric(
        "Best Sales Month",
        str(best_month["month"]),
    )

    c4.metric(
        "Latest Monthly Growth",
        f"{latest_growth:+.2f}%" if latest_growth is not None else "N/A",
        delta=(
            f"{latest_growth:+.2f}%"
            if latest_growth is not None
            else None
        ),
    )

    st.divider()

    # --------------------------------------
    # Monthly Revenue Trend
    # --------------------------------------

    st.subheader("Monthly Revenue Trend")

    revenue_fig = px.area(
        monthly_sales,
        x="month",
        y="total_revenue",
        markers=True,
        title="Monthly Revenue",
        labels={
            "month": "Month",
            "total_revenue": "Revenue",
        },
        template="plotly_white",
    )

    revenue_fig.update_layout(
        height=420,
        hovermode="x unified",
    )

    st.plotly_chart(
        revenue_fig,
        width="stretch",
    )

    st.divider()

    # --------------------------------------
    # Monthly Orders & Average Order Value
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Monthly Order Volume")

        orders_fig = px.bar(
            monthly_sales,
            x="month",
            y="total_orders",
            title="Orders per Month",
            labels={
                "month": "Month",
                "total_orders": "Total Orders",
            },
            template="plotly_white",
        )

        orders_fig.update_layout(
            height=400,
        )

        st.plotly_chart(
            orders_fig,
            width="stretch",
        )

    with col2:

        st.subheader("Average Order Value")

        aov_fig = px.line(
            monthly_sales,
            x="month",
            y="avg_order_value",
            markers=True,
            title="Average Order Value Over Time",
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

    st.divider()

    # --------------------------------------
    # Month-over-Month Revenue Growth
    # --------------------------------------

    st.subheader("Monthly Revenue Growth")

    growth_data = monthly_sales.dropna(
        subset=["revenue_growth"]
    ).copy()

    if not growth_data.empty:

        growth_fig = px.bar(
            growth_data,
            x="month",
            y="revenue_growth",
            title="Month-over-Month Revenue Growth",
            labels={
                "month": "Month",
                "revenue_growth": "Revenue Growth (%)",
            },
            color="revenue_growth",
            color_continuous_scale="RdYlGn",
            template="plotly_white",
        )

        growth_fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="gray",
        )

        growth_fig.update_layout(
            height=420,
            coloraxis_showscale=False,
        )

        growth_fig.update_yaxes(
            ticksuffix="%",
        )

        st.plotly_chart(
            growth_fig,
            width="stretch",
        )

    else:

        st.info(
            "Not enough monthly data to calculate revenue growth."
        )

    st.divider()

    # --------------------------------------
    # Monthly Sales Details
    # --------------------------------------

    st.subheader("Monthly Sales Details")

    st.dataframe(
        monthly_sales,
        width="stretch",
        hide_index=True,
        column_config={
            "total_revenue": st.column_config.NumberColumn(
                "Total Revenue",
                format="%.2f",
            ),
            "avg_order_value": st.column_config.NumberColumn(
                "Average Order Value",
                format="%.2f",
            ),
            "total_orders": st.column_config.NumberColumn(
                "Total Orders",
                format="%d",
            ),
            "revenue_growth": st.column_config.NumberColumn(
                "Revenue Growth",
                format="%.2f%%",
            ),
        },
    )



# ==========================================
# PAGE 3: Product Analysis
# ==========================================

elif page == "Product Analysis":

    st.header("Product Analysis")

    st.markdown(
        """
        Explore product sales, revenue, profitability,
        category contribution, and brand performance.
        """
    )

    # --------------------------------------
    # Load Product Data
    # --------------------------------------

    try:
        product_summary = load_product_summary().iloc[0]
        products = load_product_metrics()
        product_categories = load_product_category_metrics()
        product_brands = load_product_brand_metrics()
        monthly_products = load_monthly_product_metrics()

    except Exception as exc:
        st.error(f"Could not load product analytics: {exc}")
        st.stop()

    # --------------------------------------
    # Product Overview KPIs
    # --------------------------------------

    st.subheader("Product Performance Overview")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Products Sold",
        f"{product_summary['products_sold']:,.0f}",
    )

    c2.metric(
        "Units Sold",
        f"{product_summary['units_sold']:,.0f}",
    )

    c3.metric(
        "Total Revenue",
        f"{product_summary['total_revenue']:,.2f}",
    )

    c4.metric(
        "Gross Product Profit",
        f"{product_summary['gross_product_profit']:,.2f}",
    )

    c5.metric(
        "Gross Margin",
        f"{product_summary['gross_margin_pct']:.2f}%",
    )

    st.caption(
        "Gross product profit is calculated using actual item selling "
        "prices minus product cost. It excludes freight and operating expenses."
    )

    st.divider()

    # --------------------------------------
    # Category Performance
    # --------------------------------------

    st.subheader("Category Performance")

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            product_categories.sort_values("revenue"),
            x="revenue",
            y="category",
            orientation="h",
            title="Revenue by Category",
            labels={
                "revenue": "Revenue",
                "category": "Category",
            },
            text_auto=".3s",
            template="plotly_white",
        )

        fig.update_layout(height=430)

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with col2:

        fig = px.pie(
            product_categories,
            names="category",
            values="revenue",
            hole=0.5,
            title="Revenue Contribution by Category",
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
        )

        fig.update_layout(height=430)

        st.plotly_chart(
            fig,
            width="stretch",
        )

    # --------------------------------------
    # Category Profitability
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            product_categories.sort_values("gross_profit"),
            x="gross_profit",
            y="category",
            orientation="h",
            title="Gross Profit by Category",
            labels={
                "gross_profit": "Gross Product Profit",
                "category": "Category",
            },
            text_auto=".3s",
            template="plotly_white",
        )

        fig.update_layout(height=430)

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with col2:

        fig = px.bar(
            product_categories.sort_values("gross_margin_pct"),
            x="gross_margin_pct",
            y="category",
            orientation="h",
            title="Gross Margin by Category",
            labels={
                "gross_margin_pct": "Gross Margin (%)",
                "category": "Category",
            },
            text=product_categories.sort_values(
                "gross_margin_pct"
            )["gross_margin_pct"].map(
                lambda x: f"{x:.1f}%"
            ),
            template="plotly_white",
        )

        fig.update_layout(height=430)
        fig.update_xaxes(ticksuffix="%")

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.divider()

    # --------------------------------------
    # Brand Performance
    # --------------------------------------

    st.subheader("Brand Performance")

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            product_brands.sort_values("revenue"),
            x="revenue",
            y="brand",
            orientation="h",
            title="Revenue by Brand",
            labels={
                "revenue": "Revenue",
                "brand": "Brand",
            },
            text_auto=".3s",
            template="plotly_white",
        )

        fig.update_layout(height=430)

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with col2:

        fig = px.bar(
            product_brands.sort_values("gross_margin_pct"),
            x="gross_margin_pct",
            y="brand",
            orientation="h",
            title="Gross Margin by Brand",
            labels={
                "gross_margin_pct": "Gross Margin (%)",
                "brand": "Brand",
            },
            text=product_brands.sort_values(
                "gross_margin_pct"
            )["gross_margin_pct"].map(
                lambda x: f"{x:.1f}%"
            ),
            template="plotly_white",
        )

        fig.update_layout(height=430)
        fig.update_xaxes(ticksuffix="%")

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.divider()

    # --------------------------------------
    # Monthly Product Trends
    # --------------------------------------

    st.subheader("Monthly Product Trends")

    monthly_products = monthly_products.sort_values(
        "month"
    ).copy()

    col1, col2 = st.columns(2)

    with col1:

        fig = px.area(
            monthly_products,
            x="month",
            y="revenue",
            title="Monthly Product Revenue",
            labels={
                "month": "Month",
                "revenue": "Revenue",
            },
            template="plotly_white",
        )

        fig.update_layout(
            height=420,
            hovermode="x unified",
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with col2:

        fig = px.line(
            monthly_products,
            x="month",
            y="units_sold",
            markers=True,
            title="Monthly Units Sold",
            labels={
                "month": "Month",
                "units_sold": "Units Sold",
            },
            template="plotly_white",
        )

        fig.update_layout(
            height=420,
            hovermode="x unified",
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.divider()

    # --------------------------------------
    # Top 10 Products
    # --------------------------------------

    st.subheader("Top 10 Products")

    ranking_metric = st.selectbox(
        "Rank products by",
        options=[
            "Revenue",
            "Units Sold",
            "Gross Profit",
        ],
    )

    ranking_column = {
        "Revenue": "revenue",
        "Units Sold": "units_sold",
        "Gross Profit": "gross_profit",
    }[ranking_metric]

    top_products = (
        products.nlargest(10, ranking_column)
        .sort_values(ranking_column, ascending=True)
    )

    fig = px.bar(
        top_products,
        x=ranking_column,
        y="product_name",
        orientation="h",
        color="category",
        title=f"Top 10 Products by {ranking_metric}",
        labels={
            ranking_column: ranking_metric,
            "product_name": "Product",
            "category": "Category",
        },
        hover_data=[
            "brand",
            "units_sold",
            "revenue",
            "gross_profit",
        ],
        template="plotly_white",
    )

    fig.update_layout(
        height=550,
        yaxis_title="",
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )

    st.divider()

    # --------------------------------------
    # Price vs Sales Analysis
    # --------------------------------------

    st.subheader("Product Price vs Sales")

    fig = px.scatter(
        products,
        x="avg_selling_price",
        y="units_sold",
        size="revenue",
        color="category",
        hover_name="product_name",
        hover_data=[
            "brand",
            "revenue",
            "gross_profit",
            "gross_margin_pct",
        ],
        title="Average Selling Price vs Units Sold",
        labels={
            "avg_selling_price": "Average Selling Price",
            "units_sold": "Units Sold",
            "category": "Category",
            "revenue": "Revenue",
        },
        template="plotly_white",
        size_max=35,
    )

    fig.update_layout(height=550)

    st.plotly_chart(
        fig,
        width="stretch",
    )

    st.divider()

    # --------------------------------------
    # Product Performance Details
    # --------------------------------------

    st.subheader("Product Performance Details")

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        category_options = [
            "All Categories"
        ] + sorted(
            products["category"].dropna().unique().tolist()
        )

        selected_category = st.selectbox(
            "Filter by Category",
            category_options,
        )

    with filter_col2:

        brand_options = [
            "All Brands"
        ] + sorted(
            products["brand"].dropna().unique().tolist()
        )

        selected_brand = st.selectbox(
            "Filter by Brand",
            brand_options,
        )

    filtered_products = products.copy()

    if selected_category != "All Categories":
        filtered_products = filtered_products[
            filtered_products["category"] == selected_category
        ]

    if selected_brand != "All Brands":
        filtered_products = filtered_products[
            filtered_products["brand"] == selected_brand
        ]

    st.caption(
        f"Showing {len(filtered_products):,} products"
    )

    st.dataframe(
        filtered_products.sort_values(
            "revenue",
            ascending=False,
        ),
        width="stretch",
        hide_index=True,
        column_config={
            "catalog_price": st.column_config.NumberColumn(
                "Catalog Price",
                format="%.2f",
            ),
            "cost": st.column_config.NumberColumn(
                "Product Cost",
                format="%.2f",
            ),
            "units_sold": st.column_config.NumberColumn(
                "Units Sold",
                format="%d",
            ),
            "orders_count": st.column_config.NumberColumn(
                "Product-Order Occurrences",
                format="%d",
            ),
            "revenue": st.column_config.NumberColumn(
                "Revenue",
                format="%.2f",
            ),
            "gross_profit": st.column_config.NumberColumn(
                "Gross Product Profit",
                format="%.2f",
            ),
            "avg_selling_price": st.column_config.NumberColumn(
                "Average Selling Price",
                format="%.2f",
            ),
            "gross_margin_pct": st.column_config.NumberColumn(
                "Gross Margin (%)",
                format="%.2f%%",
            ),
        },
    )

# ==========================================
# PAGE 4: Geographic Analysis
# ==========================================

elif page == "Geographic Analysis":

    st.header("Geographic & Delivery Performance")

    # --------------------------------------
    # Load Urban Delivery Data
    # --------------------------------------

    try:
        urban_summary = load_urban_summary()
        delivery_states = load_state_delivery_metrics()
        delivery_cities = load_city_delivery_metrics()
        zip_metrics = load_zip_delivery_metrics()
        hotspots = load_delivery_hotspots()

    except Exception as exc:
        st.error(
            f"Could not load geographic delivery data: {exc}"
        )

        st.info(
            "Check that app/data/urban_delivery_features.parquet "
            "exists and the Urban functions in app/database.py work."
        )

        st.stop()

    # --------------------------------------
    # Dataset Notice
    # --------------------------------------

    st.info(
        "Delivery analytics are based on a synthetic dataset. "
        "Delivery delays are simulated, and geographic distances "
        "are approximate ZIP-level seller-to-customer distances."
    )

    # --------------------------------------
    # Urban Delivery KPIs
    # --------------------------------------

    st.subheader("Delivery Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Orders",
        f"{urban_summary['total_orders']:,.0f}",
    )

    c2.metric(
        "Late Delivery Rate",
        f"{urban_summary['late_rate']:.2%}",
    )

    c3.metric(
        "Cancellation Rate",
        f"{urban_summary['cancellation_rate']:.2%}",
    )

    c4.metric(
        "Avg. Delivery Distance",
        f"{urban_summary['avg_primary_distance_km']:,.0f} km",
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Delivered Orders",
        f"{urban_summary['delivered_orders']:,.0f}",
    )

    c2.metric(
        "Late Orders",
        f"{urban_summary['late_orders']:,.0f}",
    )

    c3.metric(
        "Canceled Orders",
        f"{urban_summary['canceled_orders']:,.0f}",
    )

    st.divider()

    # --------------------------------------
    # Existing Geographic Visualizations
    # --------------------------------------

    st.subheader("Sales by State")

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

    st.divider()

    # --------------------------------------
    # ZIP-Level Geographic Map
    # --------------------------------------

    st.subheader("ZIP-Level Delivery Map")

    map_metric = st.selectbox(
        "Color map by",
        options=[
            "Late Delivery Rate",
            "Cancellation Rate",
            "Order Volume",
        ],
    )

    color_column = {
        "Late Delivery Rate": "late_rate",
        "Cancellation Rate": "cancellation_rate",
        "Order Volume": "total_orders",
    }[map_metric]

    map_data = zip_metrics.dropna(
        subset=[
            "latitude",
            "longitude",
            color_column,
        ]
    ).copy()

    # Geographic data validation
    st.caption(
        f"ZIP Codes displayed: "
        f"{map_data['zip_code'].nunique():,} | "
        f"States covered: {map_data['state'].nunique():,}"
    )

    if not map_data.empty:

        fig = px.scatter_geo(
            map_data,
            lat="latitude",
            lon="longitude",
            scope="usa",
            size="total_orders",
            color=color_column,
            hover_name="city",
            hover_data={
                "zip_code": True,
                "state": True,
                "total_orders": ":,",
                "delivered_orders": ":,",
                "late_rate": ":.2%",
                "cancellation_rate": ":.2%",
                "latitude": False,
                "longitude": False,
            },
            color_continuous_scale=(
                "Viridis"
                if color_column == "total_orders"
                else "RdYlBu_r"
            ),
            size_max=18,
            projection="albers usa",
            title=f"Geographic Distribution by {map_metric}",
        )

        # Marker styling
        fig.update_traces(
            marker=dict(
                opacity=0.85,
                line=dict(
                    color="white",
                    width=1,
                ),
            )
        )

        # Map styling
        fig.update_geos(
            showcountries=True,
            showland=True,
            landcolor="#F2F4F7",
            showocean=True,
            oceancolor="#EAF1F8",
            showlakes=True,
            lakecolor="#EAF1F8",
            subunitcolor="#8993A4",
            fitbounds="locations",
        )

        fig.update_layout(
            height=650,
            margin={
                "r": 10,
                "t": 55,
                "l": 10,
                "b": 10,
            },
            coloraxis_colorbar=dict(
                title=(
                    "Orders"
                    if color_column == "total_orders"
                    else "Delivery Rate"
                ),
                thickness=15,
            ),
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    else:
        st.warning(
            "No valid geographic coordinates available."
        )

    st.caption(
        "Each point represents a customer ZIP code. "
        "Marker size represents order volume. "
        "Color represents the selected metric."
    )

    st.divider()

    # --------------------------------------
    # Delivery Performance by State
    # --------------------------------------

    st.subheader("Delivery Performance by State")

    state_metric_col1, state_metric_col2 = st.columns(2)

    with state_metric_col1:

        fig = px.bar(
            delivery_states.sort_values("late_rate"),
            x="late_rate",
            y="state",
            orientation="h",
            title="Late Delivery Rate by State",
            labels={
                "late_rate": "Late Delivery Rate",
                "state": "State",
            },
            text=delivery_states.sort_values("late_rate")[
                "late_rate"
            ].map(lambda x: f"{x:.1%}"),
            template="plotly_white",
        )

        fig.update_layout(height=450)
        fig.update_xaxes(tickformat=".0%")

        st.plotly_chart(
            fig,
            width="stretch",
        )

    with state_metric_col2:

        fig = px.bar(
            delivery_states.sort_values("cancellation_rate"),
            x="cancellation_rate",
            y="state",
            orientation="h",
            title="Cancellation Rate by State",
            labels={
                "cancellation_rate": "Cancellation Rate",
                "state": "State",
            },
            template="plotly_white",
        )

        fig.update_layout(height=450)
        fig.update_xaxes(tickformat=".0%")

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.subheader("Delivery State Metrics")

    st.dataframe(
        delivery_states,
        width="stretch",
        hide_index=True,
        column_config={
            "late_rate": st.column_config.NumberColumn(
                "Late Delivery Rate",
                format="percent",
            ),
            "cancellation_rate": st.column_config.NumberColumn(
                "Cancellation Rate",
                format="percent",
            ),
            "total_revenue": st.column_config.NumberColumn(
                "Total Order Value",
                format="%.2f",
            ),
            "avg_order_value": st.column_config.NumberColumn(
                "Average Order Value",
                format="%.2f",
            ),
            "avg_distance_km": st.column_config.NumberColumn(
                "Average Distance (km)",
                format="%.2f",
            ),
        },
    )

    st.divider()

    # --------------------------------------
    # City Performance
    # --------------------------------------

    st.subheader("City Service Performance")

    st.dataframe(
        delivery_cities,
        width="stretch",
        hide_index=True,
        column_config={
            "late_rate": st.column_config.NumberColumn(
                "Late Delivery Rate",
                format="percent",
            ),
            "cancellation_rate": st.column_config.NumberColumn(
                "Cancellation Rate",
                format="percent",
            ),
            "avg_order_value": st.column_config.NumberColumn(
                "Average Order Value",
                format="%.2f",
            ),
            "avg_distance_km": st.column_config.NumberColumn(
                "Average Distance (km)",
                format="%.2f",
            ),
        },
    )

    st.divider()

    # --------------------------------------
    # Delivery Hotspots
    # --------------------------------------

    st.subheader("Delivery Hotspots")

    st.markdown(
        """
        ZIP codes with late-delivery rates statistically above
        the overall delivered-order rate, based on the current
        approximate binomial z-score method.
        """
    )

    hotspot_only = hotspots[
        hotspots["is_hotspot"] == True
    ].copy()

    if not hotspot_only.empty:

        st.metric(
            "Detected Hotspot ZIP Codes",
            f"{len(hotspot_only):,}",
        )

        st.dataframe(
            hotspot_only,
            width="stretch",
            hide_index=True,
            column_config={
                "late_rate": st.column_config.NumberColumn(
                    "Late Delivery Rate",
                    format="percent",
                ),
                "baseline_rate": st.column_config.NumberColumn(
                    "Overall Late Rate",
                    format="percent",
                ),
                "z_score": st.column_config.NumberColumn(
                    "Z-Score",
                    format="%.2f",
                ),
            },
        )

    else:
        st.success("No delivery hotspots detected.")

    # --------------------------------------
    # ZIP Performance Details
    # --------------------------------------

    st.divider()

    st.subheader("ZIP Code Performance")

    st.dataframe(
        zip_metrics,
        width="stretch",
        hide_index=True,
        column_config={
            "late_rate": st.column_config.NumberColumn(
                "Late Delivery Rate",
                format="percent",
            ),
            "cancellation_rate": st.column_config.NumberColumn(
                "Cancellation Rate",
                format="percent",
            ),
            "avg_order_value": st.column_config.NumberColumn(
                "Average Order Value",
                format="%.2f",
            ),
            "latitude": st.column_config.NumberColumn(
                "Latitude",
                format="%.5f",
            ),
            "longitude": st.column_config.NumberColumn(
                "Longitude",
                format="%.5f",
            ),
        },
    )


# ==========================================
# PAGE 5: Combined Order Prediction
# ==========================================

elif page == "Order Prediction":

    st.header("Order Prediction")

    st.markdown(
        """
        Enter the order characteristics once to get:
        an estimated order value and a High-Value classification.
        """
    )

    st.info(
        "Two trained models will be used automatically: "
        "Random Forest for value estimation and "
        "HistGradientBoosting for High-Value classification."
    )

    # --------------------------------------
    # Prediction Form
    # --------------------------------------

    with st.form("combined_prediction_form"):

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
            )

            n_distinct_products = st.number_input(
                "Number of Distinct Products",
                min_value=1,
                max_value=6,
                value=2,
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
                "Average Discount Rate",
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
            "Predict Order",
            width="stretch",
            type="primary",
        )

    # --------------------------------------
    # Run Both Models
    # --------------------------------------

    if submitted:

        if int(n_categories) > int(n_items):

            st.error(
                "Number of Categories cannot exceed "
                "Number of Items."
            )

        elif int(n_distinct_products) > int(n_items):

            st.error(
                "Number of Distinct Products cannot exceed "
                "Number of Items."
            )

        else:

            # Derived regression features
            is_weekend = int(dow >= 5)
            same_state = int(state == seller_state)

            # ----------------------------------
            # Regression Model Input
            # ----------------------------------

            regression_input = {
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

            # ----------------------------------
            # Classification Model Input
            # ----------------------------------

            classification_input = {
                "n_items": int(n_items),
                "total_weight_g": float(weight_g),
                "n_categories": int(n_categories),
                "purchase_month": int(month),
                "avg_discount_rate": float(discount_rate),
                "n_distinct_products": int(n_distinct_products),
            }

            try:

                with st.spinner(
                    "Running both prediction models..."
                ):

                    # Model 1: Order Value Regression
                    predicted_value = predict_order_value(
                        regression_input
                    )

                    # Model 2: High-Value Classification
                    classification_result = predict_high_value_order(
                        classification_input
                    )

                st.success(
                    "Both predictions generated successfully."
                )

                st.divider()

                # ----------------------------------
                # Final Results
                # ----------------------------------

                st.subheader("Prediction Results")

                result_col1, result_col2 = st.columns(2)

                with result_col1:

                    st.metric(
                        "Predicted Order Value",
                        f"{predicted_value:,.2f}",
                    )

                    st.caption(
                        "Estimated monetary value from Random Forest Regression."
                    )

                with result_col2:

                    st.metric(
                        "Order Classification",
                        classification_result["label"],
                    )

                    st.caption(
                        "Classification from HistGradientBoosting."
                    )

                st.divider()

                # ----------------------------------
                # High-Value Probability
                # ----------------------------------

                st.subheader(
                    "High-Value Classification Details"
                )

                probability = classification_result["probability"]
                threshold = classification_result["threshold"]

                prob_col1, prob_col2 = st.columns(2)

                prob_col1.metric(
                    "High-Value Probability",
                    f"{probability:.2%}",
                )

                prob_col2.metric(
                    "Classification Threshold",
                    f"{threshold:.0%}",
                )

                st.progress(
                    min(max(probability, 0.0), 1.0)
                )

                if classification_result["prediction"] == 1:

                    st.success(
                        "The model classifies this order as High Value."
                    )

                else:

                    st.info(
                        "The model classifies this order as Regular Value."
                    )

                st.caption(
                    f"High-Value target cutoff: "
                    f"{classification_result['cutoff']:,.2f}"
                )

                st.caption(
                    "The monetary cutoff defines the target class "
                    "in the training data. The probability threshold "
                    "is used by the classifier to make its decision."
                )

                # ----------------------------------
                # Model Inputs
                # ----------------------------------

                with st.expander("View Model Input Features"):

                    st.markdown("**Regression Input**")
                    st.json(regression_input)

                    st.markdown("**Classification Input**")
                    st.json(classification_input)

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
