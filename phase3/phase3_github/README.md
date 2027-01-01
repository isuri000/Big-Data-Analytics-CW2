# Phase 3 - Data Serving and Visualisation

Big Data Analytics Coursework (6DATA006W.1)

## 3.1 Azure Cosmos DB

- Serverless Cosmos DB
- Partition key: /product_id
- 1,000 product documents
- Point read: 1.00 RU
- Single-partition query: 2.82 RU
- Cross-partition query: 12.27 RU
- Low satisfaction records: 396

## 3.2 Azure Data Explorer

- Silver dataset: 9,000 records
- Category aggregation
- Text search
- Daily event volume analysis

## 3.3 Streamlit Dashboard

- Live Cosmos DB connectivity
- Category filtering
- Product KPIs and visualisations
- Offline Gold Parquet mode

## Installation

pip install -r requirements.txt

## Run Dashboard

streamlit run dashboard/app.py

## Configuration

Set the following environment variables for live mode:

- COSMOS_ENDPOINT
- COSMOS_KEY
- COSMOS_DATABASE
- COSMOS_CONTAINER

Credentials are excluded from this repository.

## Reproducibility Note

Source scripts were reconstructed following Cloud Shell
session loss. Reported benchmark results are from the
original successful execution. Reconstructed scripts
have not been fully runtime-tested.
