"""Unit tests for FOCUS 1.0 normalization and schema validation."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from finopsflow.ingestion import AWSBillingIngestor, AzureBillingIngestor
from finopsflow.normalization import (
    ALLOWED_CHARGE_CATEGORIES,
    FOCUS_ARROW_SCHEMA,
    FOCUS_COLUMNS,
    FocusValidationError,
    dataframe_to_focus_table,
    normalize_to_focus,
    resolve_service_category,
    to_cloud_costs_dataframe,
    to_unit_economics_dataframe,
)
from finopsflow.sample_data import (
    build_sample_aws_cur_dataframe,
    build_sample_azure_billing_dataframe,
)


def test_service_category_resolution() -> None:
    assert resolve_service_category("Amazon EC2") == "Compute"
    assert resolve_service_category("Amazon S3") == "Storage"
    assert resolve_service_category("Azure SQL Database") == "Databases"
    assert resolve_service_category("Unknown Custom Tool") == "Other"


def test_aws_focus_normalization_schema_and_tags() -> None:
    ingested = AWSBillingIngestor().ingest_dataframe(build_sample_aws_cur_dataframe())
    table = normalize_to_focus(ingested)

    assert table.schema.equals(FOCUS_ARROW_SCHEMA)
    assert table.column_names == list(FOCUS_COLUMNS)
    assert table.num_rows == 4

    df = table.to_pandas()
    assert set(df["ProviderName"]) == {"AWS"}
    assert set(df["ChargeCategory"]).issubset(set(ALLOWED_CHARGE_CATEGORIES))
    assert df.loc[0, "ServiceCategory"] == "Compute"
    assert df.loc[0, "RegionName"] == "US East (N. Virginia)"
    assert df.loc[0, "ResourceName"] == "i-0abc12345"
    assert df.loc[3, "ChargeCategory"] == "Credit"

    tags = json.loads(df.loc[0, "Tags"])
    assert tags["user_id"] == "User1"
    assert tags["api_calls"] == "1000"
    assert tags["env"] == "prod"


def test_azure_focus_normalization_schema_and_tags() -> None:
    ingested = AzureBillingIngestor().ingest_dataframe(build_sample_azure_billing_dataframe())
    table = normalize_to_focus(ingested)

    assert table.schema.equals(FOCUS_ARROW_SCHEMA)
    assert table.num_rows == 3

    df = table.to_pandas()
    assert set(df["ProviderName"]) == {"Azure"}
    assert df.loc[0, "ServiceCategory"] == "Compute"
    assert df.loc[0, "RegionName"] == "East US"
    assert df.loc[1, "ServiceCategory"] == "Storage"

    row1_tags = json.loads(df.loc[1, "Tags"])
    assert row1_tags == {"api_calls": "2500", "env": "prod", "user_id": "User3"}


def test_unit_economics_projection() -> None:
    aws_table = normalize_to_focus(
        AWSBillingIngestor().ingest_dataframe(build_sample_aws_cur_dataframe())
    )
    ue_df = to_unit_economics_dataframe(aws_table)

    assert list(ue_df.columns) == ["date", "provider", "service", "user_id", "api_calls", "cost"]
    assert ue_df.loc[0, "user_id"] == "User1"
    assert ue_df.loc[0, "api_calls"] == 1000
    assert ue_df.loc[0, "cost"] == pytest.approx(48.5)


def test_cloud_costs_projection_matches_member3_schema() -> None:
    expected_columns = [
        "BillingPeriodStart",
        "BillingPeriodEnd",
        "ChargePeriodStart",
        "ChargePeriodEnd",
        "BillingAccountId",
        "BillingAccountName",
        "SubAccountId",
        "SubAccountName",
        "Provider",
        "Publisher",
        "ServiceName",
        "ServiceCategory",
        "ResourceId",
        "ResourceName",
        "ChargeCategory",
        "ChargeClass",
        "PricingCategory",
        "ConsumedQuantity",
        "ConsumedUnit",
        "BilledCost",
        "EffectiveCost",
        "ListCost",
        "BillingCurrency",
        "CommitmentDiscountId",
        "Tags",
        "api_calls",
        "user_id",
    ]
    azure_table = normalize_to_focus(
        AzureBillingIngestor().ingest_dataframe(build_sample_azure_billing_dataframe())
    )
    cc_df = to_cloud_costs_dataframe(azure_table)

    assert list(cc_df.columns) == expected_columns
    assert cc_df.loc[0, "Provider"] == "Azure"
    assert cc_df.loc[0, "Publisher"] == "Microsoft"
    assert cc_df.loc[0, "user_id"] == "User1"
    assert cc_df.loc[0, "api_calls"] == 1500
    assert cc_df.loc[0, "ChargeClass"] == "Regular"


def test_focus_validation_rejects_invalid_charge_category() -> None:
    ingested = AzureBillingIngestor().ingest_dataframe(build_sample_azure_billing_dataframe())
    df = normalize_to_focus(ingested).to_pandas()
    df.loc[0, "ChargeCategory"] = "InvalidCategory"

    with pytest.raises(FocusValidationError, match="Invalid FOCUS ChargeCategory"):
        dataframe_to_focus_table(df)


def test_focus_validation_rejects_inverted_period() -> None:
    ingested = AzureBillingIngestor().ingest_dataframe(build_sample_azure_billing_dataframe())
    df = normalize_to_focus(ingested).to_pandas()
    df.loc[0, "ChargePeriodEnd"] = df.loc[0, "ChargePeriodStart"] - pd.Timedelta(hours=1)

    with pytest.raises(FocusValidationError, match="ChargePeriodEnd"):
        dataframe_to_focus_table(df)
