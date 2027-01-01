import os
from pathlib import Path

import pandas as pd
import streamlit as st
from azure.cosmos import CosmosClient

st.set_page_config(
    page_title="Electronics Analytics Dashboard",
    layout="wide"
)

st.title("Electronics Analytics Dashboard")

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

try:
    if mode == "Cosmos DB":
        df = load_cosmos()
    else:
        path = Path(__file__).parent / "gold_export.parquet"
        df = pd.read_parquet(path)

    categories = ["All"] + sorted(
        df["category"].dropna().unique().tolist()
    )

    category = st.sidebar.selectbox(
        "Select Category", categories
    )

    if category != "All":
        df = df[df["category"] == category]

    if mode == "Cosmos DB":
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

        st.subheader("Product Distribution by Category")
        st.bar_chart(df.groupby("category").size())

        st.subheader("10 Lowest-Rated Products")
        st.dataframe(
            df.nsmallest(10, "secondary_metric")[
                ["product_id", "category",
                 "primary_metric", "secondary_metric"]
            ],
            use_container_width=True
        )

    else:
        st.subheader("Offline Gold Analytics")
        st.dataframe(df, use_container_width=True)

        numeric = df.select_dtypes(
            include="number"
        ).columns.tolist()

        if numeric and not df.empty:
            metric = st.selectbox("Select Metric", numeric)
            st.bar_chart(
                df.groupby("category")[metric].mean()
            )

except Exception as error:
    st.error(f"Unable to load data: {error}")
