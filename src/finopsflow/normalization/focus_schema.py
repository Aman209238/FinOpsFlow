"""Canonical FOCUS 1.0 PyArrow schema, validation, and category mappings."""

from __future__ import annotations

import pandas as pd
import pyarrow as pa

FOCUS_VERSION = "1.0"

ALLOWED_CHARGE_CATEGORIES: tuple[str, ...] = (
    "Usage",
    "Purchase",
    "Tax",
    "Credit",
    "Adjustment",
)

NON_NULL_FOCUS_COLUMNS: tuple[str, ...] = (
    "BillingCurrency",
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd",
    "ChargeCategory",
    "ProviderName",
    "PublisherName",
    "ServiceName",
    "ServiceCategory",
    "BilledCost",
    "EffectiveCost",
)

SERVICE_CATEGORY_MAP: dict[str, str] = {
    # Compute
    "amazon ec2": "Compute",
    "amazon elastic compute cloud": "Compute",
    "ec2": "Compute",
    "aws lambda": "Compute",
    "lambda": "Compute",
    "amazon ecs": "Compute",
    "amazon eks": "Compute",
    "virtual machines": "Compute",
    "vm": "Compute",
    "azure app service": "Compute",
    "azure functions": "Compute",
    "azure kubernetes service": "Compute",
    # Storage
    "amazon s3": "Storage",
    "amazon simple storage service": "Storage",
    "s3": "Storage",
    "amazon ebs": "Storage",
    "amazon efs": "Storage",
    "storage": "Storage",
    "azure storage": "Storage",
    "blob storage": "Storage",
    # Databases
    "amazon rds": "Databases",
    "amazon dynamodb": "Databases",
    "amazon aurora": "Databases",
    "azure sql database": "Databases",
    "azure cosmos db": "Databases",
    # Networking
    "amazon vpc": "Networking",
    "amazon cloudfront": "Networking",
    "amazon route 53": "Networking",
    "elastic load balancing": "Networking",
    "virtual network": "Networking",
    "azure dns": "Networking",
    "bandwidth": "Networking",
    # Analytics & AI
    "amazon athena": "Analytics",
    "amazon redshift": "Analytics",
    "amazon emr": "Analytics",
    "azure synapse analytics": "Analytics",
    "azure data factory": "Analytics",
    "amazon sagemaker": "AI and Machine Learning",
    "azure openai": "AI and Machine Learning",
    "azure machine learning": "AI and Machine Learning",
    # Security & Management
    "aws key management service": "Security",
    "aws waf": "Security",
    "azure key vault": "Security",
    "amazon cloudwatch": "Management and Governance",
    "azure monitor": "Management and Governance",
}

FOCUS_ARROW_SCHEMA = pa.schema(
    [
        pa.field("BillingAccountId", pa.string()),
        pa.field("BillingAccountName", pa.string()),
        pa.field("SubAccountId", pa.string()),
        pa.field("SubAccountName", pa.string()),
        pa.field("BillingCurrency", pa.string(), nullable=False),
        pa.field("BillingPeriodStart", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("BillingPeriodEnd", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("ChargePeriodStart", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("ChargePeriodEnd", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("ChargeCategory", pa.string(), nullable=False),
        pa.field("ChargeDescription", pa.string()),
        pa.field("ProviderName", pa.string(), nullable=False),
        pa.field("PublisherName", pa.string(), nullable=False),
        pa.field("ServiceName", pa.string(), nullable=False),
        pa.field("ServiceCategory", pa.string(), nullable=False),
        pa.field("ResourceId", pa.string()),
        pa.field("ResourceName", pa.string()),
        pa.field("ResourceType", pa.string()),
        pa.field("RegionId", pa.string()),
        pa.field("RegionName", pa.string()),
        pa.field("BilledCost", pa.float64(), nullable=False),
        pa.field("EffectiveCost", pa.float64(), nullable=False),
        pa.field("ListCost", pa.float64()),
        pa.field("ConsumedQuantity", pa.float64()),
        pa.field("ConsumedUnit", pa.string()),
        pa.field("PricingQuantity", pa.float64()),
        pa.field("PricingUnit", pa.string()),
        pa.field("Tags", pa.string()),
    ]
)

FOCUS_COLUMNS: tuple[str, ...] = tuple(FOCUS_ARROW_SCHEMA.names)


class FocusValidationError(ValueError):
    """Raised when normalized billing records violate the FOCUS schema."""


def resolve_service_category(service_name: str | None) -> str:
    """Map a cloud service name to a FOCUS ServiceCategory."""
    if not service_name:
        return "Other"
    normalized = service_name.strip().lower()
    if normalized in SERVICE_CATEGORY_MAP:
        return SERVICE_CATEGORY_MAP[normalized]
    for key, category in SERVICE_CATEGORY_MAP.items():
        if key in normalized:
            return category
    return "Other"


def dataframe_to_focus_table(df: pd.DataFrame) -> pa.Table:
    """Convert a FOCUS-shaped pandas DataFrame into a validated PyArrow Table."""
    missing = [col for col in FOCUS_COLUMNS if col not in df.columns]
    if missing:
        raise FocusValidationError(
            f"Missing required FOCUS columns: {', '.join(missing)}"
        )

    ordered = df[list(FOCUS_COLUMNS)].copy()
    for field in FOCUS_ARROW_SCHEMA:
        if pa.types.is_timestamp(field.type):
            ordered[field.name] = pd.to_datetime(ordered[field.name], utc=True)
        elif pa.types.is_floating(field.type):
            ordered[field.name] = pd.to_numeric(ordered[field.name], errors="coerce").astype("float64")
        elif pa.types.is_string(field.type):
            ordered[field.name] = ordered[field.name].where(ordered[field.name].notna(), None)
            ordered[field.name] = ordered[field.name].map(
                lambda val: str(val) if val is not None else None
            )

    table = pa.Table.from_pandas(ordered, schema=FOCUS_ARROW_SCHEMA, preserve_index=False)
    validate_focus_table(table)
    return table


def validate_focus_table(table: pa.Table) -> None:
    """Validate column presence, null constraints, charge categories, and periods."""
    if table.num_rows == 0:
        raise FocusValidationError("Normalized FOCUS table cannot be empty.")

    if table.schema.names != list(FOCUS_COLUMNS):
        raise FocusValidationError(
            "FOCUS table schema columns do not match FOCUS_ARROW_SCHEMA."
        )

    for col_name in NON_NULL_FOCUS_COLUMNS:
        if table[col_name].null_count > 0:
            raise FocusValidationError(
                f"FOCUS column '{col_name}' contains {table[col_name].null_count} null values."
            )

    categories = set(table["ChargeCategory"].to_pylist())
    invalid_categories = categories - set(ALLOWED_CHARGE_CATEGORIES)
    if invalid_categories:
        raise FocusValidationError(
            f"Invalid FOCUS ChargeCategory values: {sorted(invalid_categories)}"
        )

    df_periods = table.select(["ChargePeriodStart", "ChargePeriodEnd"]).to_pandas()
    if (df_periods["ChargePeriodEnd"] < df_periods["ChargePeriodStart"]).any():
        raise FocusValidationError(
            "Found rows where ChargePeriodEnd is earlier than ChargePeriodStart."
        )
