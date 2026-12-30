"""AWS Cost and Usage Report (CUR) billing ingestor."""

from __future__ import annotations

import pandas as pd

from finopsflow.ingestion.base import BaseBillingIngestor


AWS_COLUMN_ALIASES: dict[str, str] = {
    "line_item_usage_start_date": "lineItem/UsageStartDate",
    "line_item_usage_end_date": "lineItem/UsageEndDate",
    "line_item_unblended_cost": "lineItem/UnblendedCost",
    "line_item_blended_cost": "lineItem/BlendedCost",
    "line_item_usage_amount": "lineItem/UsageAmount",
    "line_item_currency_code": "lineItem/CurrencyCode",
    "line_item_line_item_type": "lineItem/LineItemType",
    "line_item_line_item_description": "lineItem/LineItemDescription",
    "line_item_resource_id": "lineItem/ResourceId",
    "line_item_usage_account_id": "lineItem/UsageAccountId",
    "product_product_name": "product/ProductName",
    "product_region": "product/region",
    "pricing_unit": "pricing/unit",
    "pricing_public_on_demand_cost": "pricing/publicOnDemandCost",
    "bill_payer_account_id": "bill/PayerAccountId",
    "bill_billing_period_start_date": "bill/BillingPeriodStartDate",
    "bill_billing_period_end_date": "bill/BillingPeriodEndDate",
}


class AWSBillingIngestor(BaseBillingIngestor):
    """Ingests AWS Cost and Usage Report (CUR) CSV or Parquet exports."""

    provider = "aws"
    required_columns = (
        "lineItem/UsageStartDate",
        "lineItem/UsageEndDate",
        "product/ProductName",
        "lineItem/UnblendedCost",
        "lineItem/UsageAmount",
        "lineItem/CurrencyCode",
    )
    numeric_columns = (
        "lineItem/UnblendedCost",
        "lineItem/BlendedCost",
        "lineItem/UsageAmount",
        "pricing/publicOnDemandCost",
    )
    datetime_columns = (
        "lineItem/UsageStartDate",
        "lineItem/UsageEndDate",
        "bill/BillingPeriodStartDate",
        "bill/BillingPeriodEndDate",
    )

    def _prepare_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        rename_map = {
            col: AWS_COLUMN_ALIASES[col]
            for col in df.columns
            if col in AWS_COLUMN_ALIASES and AWS_COLUMN_ALIASES[col] not in df.columns
        }
        if rename_map:
            df = df.rename(columns=rename_map)
        return df

    def _post_process(self, df: pd.DataFrame) -> pd.DataFrame:
        df["lineItem/CurrencyCode"] = (
            df["lineItem/CurrencyCode"].fillna("USD").astype(str).str.strip().str.upper()
        )
        df["product/ProductName"] = df["product/ProductName"].fillna("Unknown").astype(str).str.strip()
        return df
