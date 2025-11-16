import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# --- CONFIGURATION ---
st.set_page_config(
    page_title="E-commerce Sales Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE_PATH = "data/US_Regional_Sales_Data.csv"


# --- DATA LOADING AND PREPROCESSING ---
@st.cache_data
def load_and_preprocess_data(file_path):
    """Loads the CSV, converts dates, and calculates financial metrics."""
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        st.error(
            f"Error: The file '{file_path}' was not found. Please ensure 'sales_data.csv' is in the same directory."
        )
        st.stop()

    # List of columns that must be numeric for calculations
    numeric_cols = ['Order Quantity', 'Unit Cost', 'Unit Price', 'Discount Applied']

    for col in numeric_cols:
        if col in df.columns:
            # Use .astype(float) to force conversion.
            # errors='coerce' turns non-numeric values (like 'N/A' or '---') into NaN (Not a Number)
            df[col] = pd.to_numeric(df[col], errors='coerce')
        else:
            st.warning(f"Financial column '{col}' not found in the dataset. KPI calculation skipped.")
            return pd.DataFrame() # Stop if critical column is missing

    # Drop any rows that couldn't be converted to a number (had invalid characters)
    # This ensures no NaN values break the calculations
    df.dropna(subset=numeric_cols, inplace=True)

    # Convert date columns to datetime objects
    date_cols = ["ProcuredDate", "OrderDate", "ShipDate", "DeliveryDate"]
    for col in date_cols:
        if col in df.columns:
            # Note: We use errors='coerce' to turn bad dates into NaT (Not a Time)
            df[col] = pd.to_datetime(df[col], errors="coerce")
        else:
            st.warning(
                f"Column '{col}' not found in the dataset. KPI calculations may be affected."
            )

    # Calculate Key Financial Metrics (Crucial for KPIs and visualization)
    if all(
        col in df.columns
        for col in ["Order Quantity", "Unit Price", "Discount Applied", "Unit Cost"]
    ):
        df["Revenue"] = (df["Order Quantity"] * df["Unit Price"]) * (
            1 - df["Discount Applied"]
        )
        df["Gross Margin"] = (df["Unit Price"] - df["Unit Cost"]) * df["Order Quantity"]
    else:
        st.error(
            "Missing columns for financial calculation (Revenue, Gross Margin). Check 'Order Quantity', 'Unit Price', 'Discount Applied', and 'Unit Cost'."
        )
        st.stop()

    return df


# Load the data - Assumes the file is named 'sales_data.csv'
df = load_and_preprocess_data(DATA_FILE_PATH)

# --- APP LAYOUT ---

st.title("Sales Performance Dashboard")
st.markdown("Julio Cedrick D. Maghanoy")
st.markdown("An interactive Sales Performance Dashboard created using Streamlit to visualize and analyze an e-commerce sales dataset.")


# --- INTERACTIVE FILTER (Requirement 3) ---
st.sidebar.header("Filter Data")

# Filter by Sales Channel
channel_options = ["All"] + list(df["Sales Channel"].unique())
selected_channels = st.sidebar.multiselect(
    "Select Sales Channel(s):",
    options=df["Sales Channel"].unique(),
    default=df["Sales Channel"].unique(),  # Select all by default
)

# Filter by Order Date Range
min_date = df["OrderDate"].min().date() if not df["OrderDate"].isnull().all() else None
max_date = df["OrderDate"].max().date() if not df["OrderDate"].isnull().all() else None

if min_date and max_date:
    date_range = st.sidebar.date_input(
        "Select Order Date Range:",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    # Ensure the date range selection is valid (start <= end)
    if len(date_range) == 2:
        start_date = pd.to_datetime(min(date_range))
        end_date = pd.to_datetime(max(date_range))
    else:
        start_date = min_date
        end_date = max_date

    # Apply all filters
    df_filtered = df[
        (df["Sales Channel"].isin(selected_channels))
        & (df["OrderDate"].dt.date >= start_date.date())
        & (df["OrderDate"].dt.date <= end_date.date())
    ]
else:
    # Apply only channel filter if date is missing
    df_filtered = df[df["Sales Channel"].isin(selected_channels)]


# --- SUMMARY STATISTICS (Requirement 2) ---
st.header("Key Performance Indicators (KPIs)")

if df_filtered.empty:
    st.warning("No data matches the selected filters.")
else:
    total_revenue = df_filtered["Revenue"].sum()
    total_orders = len(df_filtered)
    avg_order_qty = df_filtered["Order Quantity"].mean()
    total_gross_margin = df_filtered["Gross Margin"].sum()

    avg_margin_percent = (
        (total_gross_margin / total_revenue * 100) if total_revenue > 0 else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Revenue", f"${total_revenue:,.0f}")
    col2.metric("Total Orders", f"{total_orders:,.0f}")
    col3.metric("Avg. Order Quantity", f"{avg_order_qty:,.1f}")
    col4.metric("Avg. Gross Margin %", f"{avg_margin_percent:,.1f}%")

    st.markdown("---")

    # --- VISUALIZATIONS (Requirement 1) ---
    colA, colB = st.columns(2)

    with colA:
        st.subheader("Revenue by Sales Channel")

        # Aggregate data for the chart
        revenue_by_channel = (
            df_filtered.groupby("Sales Channel")["Revenue"].sum().reset_index()
        )

        # Create Bar Chart
        fig_channel = px.bar(
            revenue_by_channel,
            x="Sales Channel",
            y="Revenue",
            color="Sales Channel",
            title="Total Revenue by Channel",
            template="ggplot2",
            labels={"Revenue": "Total Revenue ($)"},
        )
        st.plotly_chart(fig_channel, use_container_width=True)

    with colB:
        st.subheader("Daily Revenue Trend")

        # Aggregate data for the chart
        daily_sales = (
            df_filtered.groupby(df_filtered["OrderDate"].dt.date)["Revenue"]
            .sum()
            .reset_index()
        )
        daily_sales.columns = ["OrderDate", "Daily Revenue"]

        # Create Line Chart
        fig_trend = px.line(
            daily_sales,
            x="OrderDate",
            y="Daily Revenue",
            title="Daily Revenue Trend over Time",
            template="plotly_white",
            labels={"OrderDate": "Order Date", "Daily Revenue": "Daily Revenue ($)"},
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    # Optional: Display a sample of the filtered raw data
    st.subheader("Filtered Data Sample")
    data_cols = [col for col in
                 ['OrderDate', 'OrderNumber', 'Sales Channel', 'Order Quantity', 'Unit Price', 'Discount Applied',
                  'Revenue', 'Gross Margin'] if col in df_filtered.columns]

    # Use the full df_filtered dataframe
    st.dataframe(
        df_filtered[data_cols],  # <<< REMOVED .head(10)
        use_container_width=True,
        # The column_config (formatting) remains here
        column_config={
            "Unit Price": st.column_config.NumberColumn("Unit Price ($)", format="$%.2f"),
            "Discount Applied": st.column_config.NumberColumn("Discount Applied (%)", format="%.1f%%"),
            "Revenue": st.column_config.NumberColumn("Revenue ($)", format="$%.2f"),
            "Gross Margin": st.column_config.NumberColumn("Gross Margin ($)", format="$%.2f"),
        }
    )
