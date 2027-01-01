
# Big Data Analytics CW2

- Student ID: 2087731
- Terminal Digit: 1
- Allocated Track: ODD
- Dataset: Consumer Electronics Sales
- Publisher: rabieelkharoua
- Records: 9000
- Licence: CC BY 4.0

## Phase 1 – Batch Lakehouse

- Azure ADLS Gen2
- Azure Databricks
- Delta Lake Medallion Architecture
- Slowly Changing Dimension Type 2
- RDD vs DataFrame benchmarking

[Phase 1 Source Code](./phase1_lakehouse)

## Phase 2 – Real-Time Stream Processing

- Azure Event Hubs
- Asynchronous Python event producer
- Azure Stream Analytics
- 10-second tumbling window aggregation
- Azure Functions for warehouse risk validation
- NORMAL and HIGH_RISK classification
- Event throughput: 9.98 events per second

[Phase 2 Source Code](./phase2_streaming)

## Phase 3 – Data Serving and Visualisation

### Azure Cosmos DB

- Serverless NoSQL database
- Partition key: `/product_id`
- 1,000 product documents
- Point read: 1.00 RU
- Single-partition query: 2.82 RU
- Cross-partition query: 12.27 RU

### Azure Data Explorer

- 9,000 Silver-layer records
- KQL category aggregation
- Text search
- Daily event volume time-series analysis

### Streamlit Dashboard

- Live Cosmos DB connectivity
- Offline Gold Parquet mode
- Interactive category filtering
- Product performance KPIs
- Customer satisfaction distribution
- Ten lowest-rated products

[Phase 3 Source Code](./phase3)

## Security

Azure credentials, access keys and connection strings are excluded from the repository.

## Reproducibility

Phase 3 source files were reconstructed following Cloud Shell session loss. Benchmark results were obtained from the original implementation. Full runtime verification of the reconstructed source code remains pending.
