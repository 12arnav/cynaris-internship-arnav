
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="CitySupply Analytics",
    page_icon="📦",
    layout="wide"
)

DATA = Path(__file__).parent


# ---------------- LOAD DATA ----------------

@st.cache_data
def load_data():
    journeys = pd.read_csv(DATA / "da_journey_records.csv")
    routes = pd.read_csv(DATA / "da_bus_routes.csv")
    summary = pd.read_csv(DATA / "da_ridership_summary.csv")

    journeys["order_date"] = pd.to_datetime(
        journeys["order_date"]
    )
    journeys["committed_delivery_date"] = pd.to_datetime(
        journeys["committed_delivery_date"]
    )
    journeys["actual_delivery_date"] = pd.to_datetime(
        journeys["actual_delivery_date"]
    )

    data = journeys.merge(
        routes[
            [
                "route_id",
                "route_name",
                "source_city",
                "destination_city",
                "distance_km",
                "carrier_type"
            ]
        ],
        on="route_id",
        how="left",
        validate="many_to_one"
    )

    return data, summary


data, summary = load_data()


# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.title("Dashboard Filters")

st.sidebar.caption(
    "Use the filters below to explore delivery performance "
    "by supplier, product category, route and order date. "
    "Select multiple values or clear selections to customise the view."
)

suppliers = sorted(data["supplier_id"].unique())
categories = sorted(data["product_category"].unique())
routes = sorted(data["route_name"].dropna().unique())

selected_suppliers = st.sidebar.multiselect(
    "Select Suppliers",
    suppliers,
    default=suppliers
)

selected_categories = st.sidebar.multiselect(
    "Product Categories",
    categories,
    default=categories
)

selected_routes = st.sidebar.multiselect(
    "Select Routes",
    routes,
    default=routes
)

date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(
        data["order_date"].min().date(),
        data["order_date"].max().date()
    )
)


# ---------------- APPLY FILTERS ----------------

filtered = data[
    data["supplier_id"].isin(selected_suppliers)
    & data["product_category"].isin(selected_categories)
    & data["route_name"].isin(selected_routes)
].copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range

    filtered = filtered[
        filtered["order_date"].dt.date.between(
            start_date, end_date
        )
    ]


# ---------------- DASHBOARD HEADER ----------------

st.title("📦 CitySupply Wholesale")

st.subheader(
    "Supply Chain & Delivery Performance Dashboard"
)

st.caption("Interactive operational performance overview")

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()


# ---------------- KPI CALCULATIONS ----------------

total_orders = len(filtered)

otif = filtered["otif"].mean() * 100
on_time = filtered["is_on_time"].mean() * 100
in_full = filtered["is_in_full"].mean() * 100

total_ordered = filtered["quantity_ordered"].sum()

quantity_fill = (
    filtered["quantity_delivered"].sum()
    / total_ordered * 100
    if total_ordered else 0
)

avg_lead = filtered["lead_time_days"].mean()
avg_variance = filtered["variance_days"].mean()
avg_defect = filtered["defect_rate"].mean()


# ---------------- KPI CARDS ----------------

st.markdown("### Executive Overview")

st.caption(
    "Key indicators summarising order fulfilment, "
    "delivery reliability and product quality."
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Orders",
    f"{total_orders:,}",
    help="Total journey records matching the selected filters."
)

c2.metric(
    "OTIF Rate",
    f"{otif:.2f}%",
    help="Percentage of orders delivered both on time and in full."
)

c3.metric(
    "On-Time Delivery",
    f"{on_time:.2f}%",
    help="Percentage of orders delivered by the committed delivery date."
)

c4.metric(
    "In-Full Delivery",
    f"{in_full:.2f}%",
    help="Percentage of orders where the full ordered quantity was delivered."
)

c5, c6, c7, c8 = st.columns(4)

c5.metric(
    "Quantity Fill Rate",
    f"{quantity_fill:.2f}%",
    help="Total quantity delivered divided by total quantity ordered."
)

c6.metric(
    "Average Lead Time",
    f"{avg_lead:.2f} days",
    help="Average number of days taken to fulfil deliveries."
)

c7.metric(
    "Delivery Variance",
    f"{avg_variance:.2f} days",
    help="Average difference between actual and committed delivery dates."
)

c8.metric(
    "Average Defect Rate",
    f"{avg_defect:.2f}",
    help="Average recorded defect-rate value in the filtered journey records."
)

st.divider()


# ---------------- MONTHLY DELIVERY TRENDS ----------------

st.markdown("### Monthly Delivery Trends")

st.caption(
    "Track changes in delivery performance over time."
)

monthly = (
    filtered.assign(
        Month=filtered["order_date"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )
    .groupby("Month")
    .agg(
        Total_Orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        On_Time_Rate=("is_on_time", "mean"),
        In_Full_Rate=("is_in_full", "mean")
    )
    .reset_index()
    .sort_values("Month")
)

for col in [
    "OTIF_Rate",
    "On_Time_Rate",
    "In_Full_Rate"
]:
    monthly[col] *= 100

monthly["Month"] = monthly["Month"].dt.strftime("%b %Y")

month_order = monthly["Month"].tolist()

fig_monthly = px.line(
    monthly,
    x="Month",
    y=[
        "OTIF_Rate",
        "On_Time_Rate",
        "In_Full_Rate"
    ],
    markers=True,
    title="Monthly Delivery Performance",
    labels={
        "value": "Performance Rate (%)",
        "Month": "Month",
        "variable": "Delivery Metric"
    },
    category_orders={"Month": month_order}
)

fig_monthly.update_layout(
    hovermode="x unified",
    legend_title_text="Performance Metric"
)

st.plotly_chart(
    fig_monthly,
    use_container_width=True
)


# ---------------- SUPPLIER PERFORMANCE ----------------

st.markdown("### Supplier Performance")

supplier_perf = (
    filtered.groupby("supplier_id")
    .agg(
        Total_Orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        Avg_Lead_Time=("lead_time_days", "mean"),
        Avg_Defect_Rate=("defect_rate", "mean")
    )
    .reset_index()
)

supplier_perf["OTIF_Rate"] *= 100

fig_supplier = px.bar(
    supplier_perf.sort_values("OTIF_Rate"),
    x="supplier_id",
    y="OTIF_Rate",
    color="OTIF_Rate",
    hover_data=[
        "Total_Orders",
        "Avg_Lead_Time",
        "Avg_Defect_Rate"
    ],
    title="Supplier-wise OTIF Performance",
    labels={
        "supplier_id": "Supplier",
        "OTIF_Rate": "OTIF (%)"
    }
)

st.plotly_chart(
    fig_supplier,
    use_container_width=True
)

st.dataframe(
    supplier_perf.sort_values(
        "OTIF_Rate",
        ascending=False
    ),
    use_container_width=True,
    hide_index=True
)


# ---------------- ROUTE PERFORMANCE ----------------

st.markdown("### Route Performance")

route_perf = (
    filtered.groupby(
        [
            "route_id",
            "route_name",
            "source_city",
            "destination_city"
        ],
        dropna=False
    )
    .agg(
        Total_Orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        Avg_Lead_Time=("lead_time_days", "mean")
    )
    .reset_index()
)

route_perf["OTIF_Rate"] *= 100

fig_route = px.bar(
    route_perf.sort_values("OTIF_Rate"),
    x="route_name",
    y="OTIF_Rate",
    color="OTIF_Rate",
    hover_data=[
        "source_city",
        "destination_city",
        "Total_Orders"
    ],
    title="Route-wise OTIF Performance",
    labels={
        "route_name": "Route",
        "OTIF_Rate": "OTIF (%)"
    }
)

st.plotly_chart(
    fig_route,
    use_container_width=True
)


# ---------------- CATEGORY ANALYSIS ----------------

st.markdown("### Product Category Analysis")

category_perf = (
    filtered.groupby("product_category")
    .agg(
        Total_Orders=("record_id", "count"),
        Quantity_Ordered=("quantity_ordered", "sum"),
        Quantity_Delivered=("quantity_delivered", "sum")
    )
    .reset_index()
)

fig_category = px.bar(
    category_perf,
    x="product_category",
    y="Total_Orders",
    color="product_category",
    title="Orders by Product Category",
    labels={
        "product_category": "Category",
        "Total_Orders": "Total Orders"
    }
)

st.plotly_chart(
    fig_category,
    use_container_width=True
)


# ---------------- DATA TABLES ----------------

with st.expander("View Filtered Journey Records"):
    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

with st.expander(
    "Monthly Supplier Summary — Available Suppliers Only"
):
    st.caption(
        "The supplied monthly summary covers S001–S005 only. "
        "It is separate from the 10-supplier journey analysis."
    )

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )


# ---------------- FOOTER ----------------

st.caption(
    "CitySupply Wholesale | Final Dashboard"
)
