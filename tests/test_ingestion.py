"""Unit tests for AWS and Azure billing ingestion."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from finopsflow.ingestion import (
    AWSBillingIngestor,
    AzureBillingIngestor,
    BillingSchemaError,
    UnsupportedProviderError,
    detect_provider,
    ingest_billing_file,
)
from finopsflow.sample_data import (
    build_sample_aws_cur_dataframe,
    build_sample_azure_billing_dataframe,
)


def test_detect_provider_aws_and_azure() -> None:
    aws_df = build_sample_aws_cur_dataframe()
    azure_df = build_sample_azure_billing_dataframe()

    assert detect_provider(aws_df.columns) == "aws"
    assert detect_provider(azure_df.columns) == "azure"


def test_detect_provider_unknown_raises() -> None:
    with pytest.raises(UnsupportedProviderError):
        detect_provider(["col_a", "col_b"])


def test_aws_ingestion_from_csv_and_parquet(tmp_path: Path) -> None:
    aws_df = build_sample_aws_cur_dataframe()
    csv_path = tmp_path / "aws.csv"
    pq_path = tmp_path / "aws.parquet"
    aws_df.to_csv(csv_path, index=False)
    aws_df.to_parquet(pq_path, index=False)

    csv_result = ingest_billing_file(csv_path)
    pq_result = ingest_billing_file(pq_path)

    assert csv_result.metadata.provider == "aws"
    assert csv_result.metadata.row_count == len(aws_df)
    assert pq_result.metadata.row_count == len(aws_df)
    assert pd.api.types.is_datetime64_any_dtype(csv_result.data["lineItem/UsageStartDate"])
    assert csv_result.data["lineItem/UnblendedCost"].dtype == "float64"


def test_azure_ingestion_with_column_aliases(tmp_path: Path) -> None:
    aliased_df = pd.DataFrame(
        [
            {
                "Date": "2026-12-01",
                "ServiceName": "Virtual Machines",
                "PreTaxCost": 64.5,
                "UsageQuantity": 12.0,
                "Currency": "usd",
                "Tags": '{"user_id": "User9", "api_calls": 420}',
            }
        ]
    )
    csv_path = tmp_path / "azure_alias.csv"
    aliased_df.to_csv(csv_path, index=False)

    result = ingest_billing_file(csv_path)
    assert result.metadata.provider == "azure"
    assert result.data.loc[0, "BillingCurrency"] == "USD"
    assert result.data.loc[0, "CostInBillingCurrency"] == pytest.approx(64.5)


def test_missing_required_columns_raises() -> None:
    bad_df = pd.DataFrame([{"lineItem/UsageStartDate": "2026-12-01"}])
    with pytest.raises(BillingSchemaError, match="Missing required AWS"):
        AWSBillingIngestor().ingest_dataframe(bad_df)


def test_non_numeric_cost_raises() -> None:
    bad_df = build_sample_azure_billing_dataframe()
    bad_df["CostInBillingCurrency"] = bad_df["CostInBillingCurrency"].astype(object)
    bad_df.loc[0, "CostInBillingCurrency"] = "not-a-number"
    with pytest.raises(BillingSchemaError, match="non-numeric"):
        AzureBillingIngestor().ingest_dataframe(bad_df)


def test_empty_file_raises(tmp_path: Path) -> None:
    empty_path = tmp_path / "empty.csv"
    pd.DataFrame(columns=["Date", "MeterCategory"]).to_csv(empty_path, index=False)
    with pytest.raises(BillingSchemaError, match="empty"):
        ingest_billing_file(empty_path, provider="azure")
