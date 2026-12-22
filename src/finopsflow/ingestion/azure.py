"""Azure Cost Management billing export ingestor."""

from __future__ import annotations

import pandas as pd

from finopsflow.ingestion.base import BaseBillingIngestor


AZURE_COLUMN_ALIASES: dict[str, str] = {
    "Date": "UsageDateTime",
    "usageDateTime": "UsageDateTime",
    "ServiceName": "MeterCategory",
    "meterCategory": "MeterCategory",
    "PreTaxCost": "CostInBillingCurrency",
    "Cost": "CostInBillingCurrency",
    "costInBillingCurrency": "CostInBillingCurrency",
    "UsageQuantity": "Quantity",
    "quantity": "Quantity",
    "Currency": "BillingCurrency",
    "BillingCurrencyCode": "BillingCurrency",
    "billingCurrency": "BillingCurrency",
    "Location": "ResourceLocation",
    "SubscriptionGuid": "SubscriptionId",
}


class AzureBillingIngestor(BaseBillingIngestor):
    """Ingests Azure Cost Management / EA billing CSV or Parquet exports."""

    provider = "azure"
    required_columns = (
        "UsageDateTime",
        "MeterCategory",
        "CostInBillingCurrency",
        "Quantity",
        "BillingCurrency",
    )
    numeric_columns = (
        "CostInBillingCurrency",
        "Quantity",
        "UnitPrice",
        "EffectivePrice",
        "PayGPrice",
    )
    datetime_columns = (
        "UsageDateTime",
        "BillingPeriodStartDate",
        "BillingPeriodEndDate",
    )

    def _prepare_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        rename_map = {
            col: AZURE_COLUMN_ALIASES[col]
            for col in df.columns
            if col in AZURE_COLUMN_ALIASES and AZURE_COLUMN_ALIASES[col] not in df.columns
        }
        if rename_map:
            df = df.rename(columns=rename_map)
        return df

    def _post_process(self, df: pd.DataFrame) -> pd.DataFrame:
        df["BillingCurrency"] = (
            df["BillingCurrency"].fillna("USD").astype(str).str.strip().str.upper()
        )
        df["MeterCategory"] = df["MeterCategory"].fillna("Unknown").astype(str).str.strip()
        return df
