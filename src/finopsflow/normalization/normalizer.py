"""Provider-specific normalizers converting raw billing data into FOCUS 1.0."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import pyarrow as pa

from finopsflow.ingestion.base import IngestionResult, UnsupportedProviderError
from finopsflow.normalization.focus_schema import (
    FOCUS_COLUMNS,
    dataframe_to_focus_table,
    resolve_service_category,
)

AWS_CHARGE_CATEGORY_MAP: dict[str, str] = {
    "usage": "Usage",
    "discountedusage": "Usage",
    "savingsplannegation": "Adjustment",
    "savingsplancoveredusage": "Usage",
    "rifee": "Purchase",
    "fee": "Purchase",
    "tax": "Tax",
    "credit": "Credit",
    "refund": "Credit",
    "edpdiscount": "Adjustment",
    "bundleddiscount": "Adjustment",
}

AZURE_CHARGE_CATEGORY_MAP: dict[str, str] = {
    "usage": "Usage",
    "purchase": "Purchase",
    "tax": "Tax",
    "credit": "Credit",
    "refund": "Credit",
    "adjustment": "Adjustment",
}

REGION_DISPLAY_NAMES: dict[str, str] = {
    "us-east-1": "US East (N. Virginia)",
    "us-east-2": "US East (Ohio)",
    "us-west-1": "US West (N. California)",
    "us-west-2": "US West (Oregon)",
    "eu-west-1": "Europe (Ireland)",
    "ap-south-1": "Asia Pacific (Mumbai)",
    "eastus": "East US",
    "eastus2": "East US 2",
    "westus": "West US",
    "westus2": "West US 2",
    "westeurope": "West Europe",
    "centralindia": "Central India",
}


def serialize_tags(tag_dict: dict[str, Any]) -> str:
    """Serialize cleaned tag key/value pairs to deterministic JSON."""
    cleaned: dict[str, str] = {}
    for key, val in tag_dict.items():
        if val is None or (isinstance(val, float) and pd.isna(val)):
            continue
        str_val = str(val).strip()
        if str_val == "" or str_val.lower() == "nan":
            continue
        cleaned[str(key).strip()] = str_val
    return json.dumps(cleaned, sort_keys=True)


def parse_tag_string(raw_tags: Any) -> dict[str, str]:
    """Parse JSON or semicolon-delimited Azure/cloud tag strings into a dict."""
    if raw_tags is None or (isinstance(raw_tags, float) and pd.isna(raw_tags)):
        return {}
    if isinstance(raw_tags, dict):
        return {str(k).strip(): str(v).strip() for k, v in raw_tags.items() if v is not None}

    text = str(raw_tags).strip()
    if not text or text.lower() in {"nan", "null", "none", "{}"}:
        return {}

    if text.startswith("{"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return {str(k).strip(): str(v).strip() for k, v in parsed.items() if v is not None}
        except json.JSONDecodeError:
            pass

    parsed_pairs: dict[str, str] = {}
    for chunk in text.split(";"):
        if "=" in chunk:
            k, v = chunk.split("=", 1)
            parsed_pairs[k.strip()] = v.strip()
        elif ":" in chunk:
            k, v = chunk.split(":", 1)
            parsed_pairs[k.strip().strip('"')] = v.strip().strip('"')
    return parsed_pairs


def resolve_region_name(region_id: Any) -> str | None:
    """Return a friendly region name when known, falling back to the raw region ID."""
    if region_id is None or (isinstance(region_id, float) and pd.isna(region_id)):
        return None
    raw = str(region_id).strip()
    if not raw or raw.lower() == "nan":
        return None
    return REGION_DISPLAY_NAMES.get(raw.lower(), raw)


def extract_resource_name(resource_id: Any) -> str | None:
    """Derive a readable ResourceName from an AWS ARN/ID or Azure resource URI."""
    if resource_id is None or (isinstance(resource_id, float) and pd.isna(resource_id)):
        return None
    raw = str(resource_id).strip()
    if not raw or raw.lower() == "nan":
        return None
    if "/" in raw:
        return raw.rsplit("/", 1)[-1] or raw
    if ":" in raw:
        return raw.rsplit(":", 1)[-1] or raw
    return raw


def _series_or_default(df: pd.DataFrame, col: str, default: Any = None) -> pd.Series:
    if col in df.columns:
        return df[col]
    return pd.Series([default] * len(df), index=df.index)


def _month_bounds(timestamps: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Compute UTC month start and next-month start from timestamps."""
    naive = timestamps.dt.tz_localize(None)
    start = naive.dt.to_period("M").dt.to_timestamp().dt.tz_localize("UTC")
    end = (naive.dt.to_period("M") + 1).dt.to_timestamp().dt.tz_localize("UTC")
    return start, end


class BaseFocusNormalizer:
    """Shared FOCUS normalization logic across cloud providers."""

    provider_name: str = ""
    publisher_name: str = ""

    def _build_focus_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError

    def normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform a validated provider DataFrame into a FOCUS-column DataFrame."""
        focus_df = self._build_focus_dataframe(df)
        return focus_df[list(FOCUS_COLUMNS)].copy()

    def normalize(self, df: pd.DataFrame) -> pa.Table:
        """Transform a provider DataFrame into a validated FOCUS PyArrow Table."""
        return dataframe_to_focus_table(self.normalize_dataframe(df))


class AWSFocusNormalizer(BaseFocusNormalizer):
    """Maps AWS CUR records to FOCUS 1.0 columns."""

    provider_name = "AWS"
    publisher_name = "Amazon Web Services"

    @staticmethod
    def _extract_row_tags(df: pd.DataFrame) -> pd.Series:
        tag_cols = [col for col in df.columns if col.startswith("resourceTags/")]
        if not tag_cols and "Tags" not in df.columns:
            return pd.Series(["{}"] * len(df), index=df.index)

        serialized: list[str] = []
        for idx in df.index:
            merged = parse_tag_string(df.at[idx, "Tags"]) if "Tags" in df.columns else {}
            for col in tag_cols:
                key = col.removeprefix("resourceTags/").removeprefix("user:")
                merged[key] = df.at[idx, col]
            serialized.append(serialize_tags(merged))
        return pd.Series(serialized, index=df.index)

    def _build_focus_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        charge_start = pd.to_datetime(df["lineItem/UsageStartDate"], utc=True)
        charge_end = pd.to_datetime(df["lineItem/UsageEndDate"], utc=True)
        default_period_start, default_period_end = _month_bounds(charge_start)

        period_start = (
            pd.to_datetime(df["bill/BillingPeriodStartDate"], utc=True)
            if "bill/BillingPeriodStartDate" in df.columns
            else default_period_start
        ).fillna(default_period_start)
        period_end = (
            pd.to_datetime(df["bill/BillingPeriodEndDate"], utc=True)
            if "bill/BillingPeriodEndDate" in df.columns
            else default_period_end
        ).fillna(default_period_end)

        raw_types = _series_or_default(df, "lineItem/LineItemType", "Usage").fillna("Usage")
        charge_category = raw_types.map(
            lambda val: AWS_CHARGE_CATEGORY_MAP.get(str(val).strip().lower(), "Usage")
        )

        service_name = df["product/ProductName"].astype(str).str.strip()
        region_id = _series_or_default(df, "product/region", None)
        resource_id = _series_or_default(df, "lineItem/ResourceId", None)

        billed_cost = df["lineItem/UnblendedCost"].astype("float64")
        effective_cost = (
            df["lineItem/BlendedCost"].fillna(billed_cost)
            if "lineItem/BlendedCost" in df.columns
            else billed_cost
        ).astype("float64")
        list_cost = (
            df["pricing/publicOnDemandCost"].fillna(billed_cost)
            if "pricing/publicOnDemandCost" in df.columns
            else billed_cost
        ).astype("float64")

        usage_qty = df["lineItem/UsageAmount"].astype("float64")
        pricing_unit = _series_or_default(df, "pricing/unit", None)

        return pd.DataFrame(
            {
                "BillingAccountId": _series_or_default(df, "bill/PayerAccountId", None),
                "BillingAccountName": _series_or_default(df, "bill/BillingEntity", "AWS"),
                "SubAccountId": _series_or_default(df, "lineItem/UsageAccountId", None),
                "SubAccountName": None,
                "BillingCurrency": df["lineItem/CurrencyCode"].astype(str).str.upper(),
                "BillingPeriodStart": period_start,
                "BillingPeriodEnd": period_end,
                "ChargePeriodStart": charge_start,
                "ChargePeriodEnd": charge_end,
                "ChargeCategory": charge_category,
                "ChargeDescription": _series_or_default(df, "lineItem/LineItemDescription", None),
                "ProviderName": self.provider_name,
                "PublisherName": self.publisher_name,
                "ServiceName": service_name,
                "ServiceCategory": service_name.map(resolve_service_category),
                "ResourceId": resource_id,
                "ResourceName": resource_id.map(extract_resource_name),
                "ResourceType": _series_or_default(df, "lineItem/UsageType", None),
                "RegionId": region_id,
                "RegionName": region_id.map(resolve_region_name),
                "BilledCost": billed_cost,
                "EffectiveCost": effective_cost,
                "ListCost": list_cost,
                "ConsumedQuantity": usage_qty,
                "ConsumedUnit": pricing_unit,
                "PricingQuantity": usage_qty,
                "PricingUnit": pricing_unit,
                "Tags": self._extract_row_tags(df),
            },
            index=df.index,
        )


class AzureFocusNormalizer(BaseFocusNormalizer):
    """Maps Azure Cost Management records to FOCUS 1.0 columns."""

    provider_name = "Azure"
    publisher_name = "Microsoft"

    @staticmethod
    def _extract_row_tags(df: pd.DataFrame) -> pd.Series:
        serialized: list[str] = []
        extra_tag_cols = [col for col in ("user_id", "api_calls") if col in df.columns]
        has_tags_col = "Tags" in df.columns

        for idx in df.index:
            merged = parse_tag_string(df.at[idx, "Tags"]) if has_tags_col else {}
            for col in extra_tag_cols:
                val = df.at[idx, col]
                if pd.notna(val) and str(val).strip() != "":
                    merged[col] = val
            serialized.append(serialize_tags(merged))
        return pd.Series(serialized, index=df.index)

    def _build_focus_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        charge_start = pd.to_datetime(df["UsageDateTime"], utc=True)
        charge_end = charge_start + pd.Timedelta(days=1)
        default_period_start, default_period_end = _month_bounds(charge_start)

        period_start = (
            pd.to_datetime(df["BillingPeriodStartDate"], utc=True)
            if "BillingPeriodStartDate" in df.columns
            else default_period_start
        ).fillna(default_period_start)
        period_end = (
            pd.to_datetime(df["BillingPeriodEndDate"], utc=True)
            if "BillingPeriodEndDate" in df.columns
            else default_period_end
        ).fillna(default_period_end)

        raw_types = _series_or_default(df, "ChargeType", "Usage").fillna("Usage")
        charge_category = raw_types.map(
            lambda val: AZURE_CHARGE_CATEGORY_MAP.get(str(val).strip().lower(), "Usage")
        )

        service_name = df["MeterCategory"].astype(str).str.strip()
        region_id = _series_or_default(df, "ResourceLocation", None)
        resource_id = _series_or_default(df, "ResourceId", None)
        resource_name = _series_or_default(df, "ResourceName", None)
        resolved_resource_name = resource_name.where(
            resource_name.notna(), resource_id.map(extract_resource_name)
        )

        billed_cost = df["CostInBillingCurrency"].astype("float64")
        quantity = df["Quantity"].astype("float64")
        effective_cost = (
            (df["EffectivePrice"] * quantity).fillna(billed_cost)
            if "EffectivePrice" in df.columns
            else billed_cost
        ).astype("float64")
        list_cost = (
            (df["PayGPrice"] * quantity).fillna(billed_cost)
            if "PayGPrice" in df.columns
            else billed_cost
        ).astype("float64")

        unit_of_measure = _series_or_default(df, "UnitOfMeasure", None)
        charge_desc = _series_or_default(df, "MeterName", None)
        publisher = _series_or_default(df, "PublisherName", self.publisher_name).fillna(
            self.publisher_name
        )

        return pd.DataFrame(
            {
                "BillingAccountId": _series_or_default(df, "BillingAccountId", None),
                "BillingAccountName": _series_or_default(df, "BillingAccountName", "Azure"),
                "SubAccountId": _series_or_default(df, "SubscriptionId", None),
                "SubAccountName": _series_or_default(df, "SubscriptionName", None),
                "BillingCurrency": df["BillingCurrency"].astype(str).str.upper(),
                "BillingPeriodStart": period_start,
                "BillingPeriodEnd": period_end,
                "ChargePeriodStart": charge_start,
                "ChargePeriodEnd": charge_end,
                "ChargeCategory": charge_category,
                "ChargeDescription": charge_desc,
                "ProviderName": self.provider_name,
                "PublisherName": publisher,
                "ServiceName": service_name,
                "ServiceCategory": service_name.map(resolve_service_category),
                "ResourceId": resource_id,
                "ResourceName": resolved_resource_name,
                "ResourceType": _series_or_default(df, "ResourceType", None),
                "RegionId": region_id,
                "RegionName": region_id.map(resolve_region_name),
                "BilledCost": billed_cost,
                "EffectiveCost": effective_cost,
                "ListCost": list_cost,
                "ConsumedQuantity": quantity,
                "ConsumedUnit": unit_of_measure,
                "PricingQuantity": quantity,
                "PricingUnit": unit_of_measure,
                "Tags": self._extract_row_tags(df),
            },
            index=df.index,
        )


_NORMALIZERS: dict[str, type[BaseFocusNormalizer]] = {
    "aws": AWSFocusNormalizer,
    "azure": AzureFocusNormalizer,
}


def get_normalizer(provider: str) -> BaseFocusNormalizer:
    """Return a FOCUS normalizer instance for the requested cloud provider."""
    normalized = provider.strip().lower()
    if normalized not in _NORMALIZERS:
        raise UnsupportedProviderError(f"No FOCUS normalizer registered for provider: {provider}")
    return _NORMALIZERS[normalized]()


def normalize_to_focus(result: IngestionResult) -> pa.Table:
    """Normalize an IngestionResult into a validated FOCUS 1.0 PyArrow Table."""
    normalizer = get_normalizer(result.metadata.provider)
    return normalizer.normalize(result.data)


def to_unit_economics_dataframe(focus_data: pa.Table | pd.DataFrame) -> pd.DataFrame:
    """Project normalized FOCUS data to Member 3's unit economics schema.

    Columns returned: date, provider, service, user_id, api_calls, cost.
    """
    df = focus_data.to_pandas() if isinstance(focus_data, pa.Table) else focus_data.copy()
    parsed_tags = df["Tags"].map(parse_tag_string)

    user_ids = parsed_tags.map(lambda tags: tags.get("user_id", "unallocated"))
    api_calls = pd.to_numeric(
        parsed_tags.map(lambda tags: tags.get("api_calls", 0)),
        errors="coerce",
    ).fillna(0).astype("int64")

    return pd.DataFrame(
        {
            "date": pd.to_datetime(df["ChargePeriodStart"], utc=True).dt.date,
            "provider": df["ProviderName"],
            "service": df["ServiceName"],
            "user_id": user_ids,
            "api_calls": api_calls,
            "cost": df["EffectiveCost"].astype("float64"),
        }
    )


def to_cloud_costs_dataframe(focus_data: pa.Table | pd.DataFrame) -> pd.DataFrame:
    """Project normalized FOCUS 1.0 data to Member 3's DuckDB cloud_costs schema.

    Matches the exact 27-column order expected by finopsflow.database.db_manager.
    """
    df = focus_data.to_pandas() if isinstance(focus_data, pa.Table) else focus_data.copy()
    parsed_tags = df["Tags"].map(parse_tag_string)

    user_ids = parsed_tags.map(lambda tags: tags.get("user_id", "unallocated"))
    api_calls = pd.to_numeric(
        parsed_tags.map(lambda tags: tags.get("api_calls", 0)),
        errors="coerce",
    ).fillna(0).astype("int64")

    return pd.DataFrame(
        {
            "BillingPeriodStart": pd.to_datetime(df["BillingPeriodStart"], utc=True).dt.date,
            "BillingPeriodEnd": pd.to_datetime(df["BillingPeriodEnd"], utc=True).dt.date,
            "ChargePeriodStart": pd.to_datetime(df["ChargePeriodStart"], utc=True).dt.tz_localize(None),
            "ChargePeriodEnd": pd.to_datetime(df["ChargePeriodEnd"], utc=True).dt.tz_localize(None),
            "BillingAccountId": df["BillingAccountId"],
            "BillingAccountName": df["BillingAccountName"],
            "SubAccountId": df["SubAccountId"],
            "SubAccountName": df["SubAccountName"],
            "Provider": df["ProviderName"],
            "Publisher": df["PublisherName"],
            "ServiceName": df["ServiceName"],
            "ServiceCategory": df["ServiceCategory"],
            "ResourceId": df["ResourceId"],
            "ResourceName": df["ResourceName"],
            "ChargeCategory": df["ChargeCategory"],
            "ChargeClass": df["ChargeCategory"].map(
                lambda cat: "Correction" if cat == "Adjustment" else "Regular"
            ),
            "PricingCategory": "Standard",
            "ConsumedQuantity": df["ConsumedQuantity"].astype("float64"),
            "ConsumedUnit": df["ConsumedUnit"],
            "BilledCost": df["BilledCost"].astype("float64"),
            "EffectiveCost": df["EffectiveCost"].astype("float64"),
            "ListCost": df["ListCost"].astype("float64"),
            "BillingCurrency": df["BillingCurrency"],
            "CommitmentDiscountId": None,
            "Tags": df["Tags"],
            "api_calls": api_calls,
            "user_id": user_ids,
        }
    )
