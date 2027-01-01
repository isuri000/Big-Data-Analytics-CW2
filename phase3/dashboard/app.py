import os
from pathlib import Path

import pandas as pd
import streamlit as st
from azure.cosmos import CosmosClient

st.set_page_config(
    page_title="GlobalMart Electronics Dashboard",
    layout="wide"
)

st.title("GlobalMart Electronics Dashboard")

mode = st.sidebar.radio(
    "Data Source",
    ["Cosmos DB", "Offline Gold Parquet"]
)

@st.cache_data(ttl=60)
def load_cosmos():
    client = CosmosClient(
        os.environ["COSMOS_ENDPOINT"],
        credential=os.environ["COSMOS_KEY"]
    )

    database = client.get_database_client(
        os.environ["COSMOS_DATABASE"]
    )

    container = database.get_container_client(
        os.environ["COSMOS_CONTAINER"]
    )

    return pd.DataFrame(list(container.query_items(
        query="SELECT * FROM c",
        enable_cross_partition_query=True
    )))

@st.cache_data
def load_offline():
    path = Path(__file__).parent / "gold_export.parquet"

    df = pd.read_parquet(path)

    return df.rename(columns={
        "avg_price_usd": "primary_metric",
        "avg_satisfaction_1_to_5": "secondary_metric"
    })

try:
    if mode == "Cosmos DB":
        df = load_cosmos()
    else:
        df = load_offline()

    st.caption(f"Data source: {mode}")

    categories = ["All"] + sorted(
        df["category"].dropna().unique().tolist()
    )

    category = st.sidebar.selectbox(
        "Select Category", categories
    )

    if category != "All":
        df = df[df["category"] == category]

    a, b, c, d = st.columns(4)

    a.metric("Total Products", len(df))

    b.metric(
        "Average Price",
        f"${df['primary_metric'].mean():,.2f}"
    )

    c.metric(
        "Average Satisfaction",
        f"{df['secondary_metric'].mean():.2f}/5"
    )

    d.metric(
        "Low Satisfaction",
        int((df["secondary_metric"] <= 2).sum())
    )

    st.subheader("Customer Satisfaction Distribution")

    distribution = (
        df["secondary_metric"]
        .value_counts()
        .sort_index()
    )

    st.bar_chart(distribution)

    st.subheader("10 Lowest-Rated Products")

    lowest = df.nsmallest(10, "secondary_metric")[
        [
            "product_id",
            "category",
            "primary_metric",
            "secondary_metric"
        ]
    ]

    st.dataframe(
        lowest.rename(columns={
            "product_id": "Product ID",
            "category": "Category",
            "primary_metric": "Price (USD)",
            "secondary_metric": "Satisfaction"
        }),
        use_container_width=True
    )

except Exception as error:
    st.error(f"Unable to load data: {error}")
