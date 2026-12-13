# Member 2: Data Ingestion & FOCUS 1.0 Normalization

This module implements **Member 2's** pipeline for **FinOpsFlow**: ingesting raw AWS and Azure billing exports, normalizing them to the canonical **FOCUS 1.0** schema using Pandas and PyArrow, validating schema/data quality, and writing Parquet outputs for downstream DuckDB analytics (Member 3) and dashboards/anomaly detection (Member 4).

## Architecture

- `src/finopsflow/ingestion/`
  - `base.py`: CSV / gzipped CSV / Parquet loader, required-column validation, safe numeric & UTC datetime coercion.
  - `aws.py`: `AWSBillingIngestor` for AWS Cost & Usage Report (CUR) exports (with snake_case alias support).
  - `azure.py`: `AzureBillingIngestor` for Azure Cost Management exports (with EA/MCA column alias support).
  - `__init__.py`: `detect_provider()` and `ingest_billing_file()` auto-detection entry point.
- `src/finopsflow/normalization/`
  - `focus_schema.py`: Strict `FOCUS_ARROW_SCHEMA` (`pyarrow.Schema`), `ServiceCategory` mapping, and `validate_focus_table()`.
  - `normalizer.py`: `AWSFocusNormalizer`, `AzureFocusNormalizer`, and `to_unit_economics_dataframe()` (projects normalized FOCUS records to `date, provider, service, user_id, api_calls, cost` for Member 3's DuckDB layer).
  - `writer.py`: `combine_focus_tables()`, `write_focus_parquet()`, and `read_focus_parquet()`.
- `src/finopsflow/sample_data.py`: Generates realistic AWS CUR and Azure billing sample CSVs in `data/sample/`.
- `src/finopsflow/pipeline.py`: End-to-end `run_pipeline()` and CLI (`python -m finopsflow.pipeline`).

## Quick Start

```bash
source .venv/bin/activate

# Run tests
pytest -v

# Run full ingestion + FOCUS normalization pipeline on sample AWS & Azure files
PYTHONPATH=src python -m finopsflow.pipeline \
  --generate-sample \
  --output data/processed/focus_billing.parquet \
  --unit-economics-output data/processed/unit_economics.csv
```
