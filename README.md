# Big Data Analytics CW2

## Student Information

- Student ID: 2087731
- Terminal Digit: 1
- Allocated Track: ODD
- Module: 6DATA006W.1 – Big Data Analytics

## Dataset Information

- Dataset: Consumer Electronics Sales
- Publisher: rabieelkharoua
- Source: Kaggle
- Original file: consumer_electronics_sales_data.csv
- Original records: 9,000
- Licence: CC BY 4.0
- Dataset URL: [INSERT KAGGLE DATASET URL]
- Access date: [INSERT ACTUAL ACCESS DATE]

The pipeline processes the original dataset into cleaned
Silver records and analytical Gold outputs. Derived data
and synthetic test inputs are used for relevant pipeline
and validation tasks.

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

## Phase 4 – MLOps and Responsible AI

### 4.1 Automated Machine Learning

- Azure Machine Learning AutoML
- Binary purchase intent classification
- Dataset: 9,000 records
- Target column: PurchaseIntent
- Best model: MaxAbsScaler and XGBoostClassifier
- Accuracy: 95.02%
- Weighted AUC: 0.95511
- ROC curve and confusion matrix evaluation
- Responsible AI feature importance and error analysis

### 4.2 Generative AI Integration

- Microsoft Foundry
- Model: GPT-4.1-mini
- Deployment: electronics-gpt41-mini
- Structured JSON inference
- Source evidence and JSON schema validation
- Sample: 10 smartphone records
- Average product price: USD 1,375.80
- Average customer satisfaction: 3.5/5
- Positive purchase intent: 60%

As ProductID values are unique, the LLM analysis uses
10 distinct records from the Smartphones category
rather than repeated observations of one product.

The findings are limited to the selected sample and
are not generalised to the entire dataset.

### 4.3 AI Safety and Guardrails

- Azure AI Content Safety API
- Input and output content moderation
- Hate, violence, self-harm and sexual content detection
- Harm severity blocking threshold: 2
- Guardrail evaluation: 10/10 tests passed
- Automated unit tests: 8/8 passed
- API failure handling
- JSON schema and source grounding validation

### Continuous Integration

GitHub Actions automatically performs:

- Python code linting using Ruff
- Automated unit testing
- Evaluation on repository pushes and pull requests

Workflow: `.github/workflows/evaluate.yml`

[Phase 4 Source Code](./phase4)

## Reproduction Instructions

1. Clone or download this repository.
2. Configure the required Azure resources.
3. Upload the original dataset to ADLS Gen2.
4. Execute the Phase 1 Databricks notebooks.
5. Configure Event Hubs, Stream Analytics and Azure Functions
   before running the Phase 2 producer.
6. Configure Cosmos DB and Azure Data Explorer for Phase 3.
7. Run the Streamlit dashboard using the appropriate data mode.
8. Import the MLTable dataset in `phase4/automl_final`
   into Azure Machine Learning for AutoML training.
9. Configure the Foundry deployment and Content Safety
   environment variables before running live LLM inference.

### Offline Phase 4 Testing

    cd phase4
    python -m unittest discover -v

Cloud API credentials are required for live inference
and Content Safety integration tests, but not for the
offline unit tests.

## Security

Azure credentials, API keys and connection strings
must not be committed to the repository.

Use environment variables to configure credentials
securely.

## Reproducibility and Limitations

Phase 3 source files were reconstructed following
Cloud Shell session loss. Benchmark results were
obtained from the original implementation. Full runtime
verification of the reconstructed source remains pending.

The Phase 4 LLM analysis is based on a limited sample.
Guardrail testing includes synthetic safety test cases.

## Demonstration Video

[INSERT DEMONSTRATION VIDEO LINK]
