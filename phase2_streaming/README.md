# Phase 2 source recovery — Track ODD
Student ID 2087731. This archive reconstructs the previously used source scripts from the conversation after an ephemeral Azure Cloud Shell reset. It does not contain the lost producer log or fabricated evidence. Dependency versions from the earlier Cloud Shell installation are not known, so requirements are unpinned. Verify code against the actual deployed version and document AI assistance according to the coursework instructions.

- Dataset: Rabie El Kharoua, Predict Consumer Electronics Sales Dataset, Kaggle v1 (CC BY 4.0).
- Producer uses deterministic seed 2087731, 100 low-satisfaction, 100 high-satisfaction and 100 mixed records to simulate shopping events; timestamps derive from the recorded replay start. These are not original clickstream observations.
- Set EH_CONNECTION securely at runtime; never commit keys. Download the original Bronze CSV as electronics.csv before running. Run against the existing electronics-events hub only if it has not been deleted and a new evidence run is needed.
- The SQL uses the actual input alias electronics-events and StreamingOutput output alias.
- The Blob trigger uses Event Grid on the HNS-enabled ADLS account and logs the coursework threshold AvgMetricValue < 0. A replayed ASA output is a separate validation test, not a newly observed original stream.
- Recover the actual ASA NDJSON from the streamingsink/year=... storage paths. Capture original producer results from the recorded video or explicitly label an additional measured test run.
