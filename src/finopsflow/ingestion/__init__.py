"""Public ingestion API and provider auto-detection."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from finopsflow.ingestion.aws import AWS_COLUMN_ALIASES, AWSBillingIngestor
from finopsflow.ingestion.azure import AZURE_COLUMN_ALIASES, AzureBillingIngestor
from finopsflow.ingestion.base import (
    SUPPORTED_PROVIDERS,
    BaseBillingIngestor,
    BillingSchemaError,
    IngestionMetadata,
    IngestionResult,
    UnsupportedProviderError,
    read_tabular_file,
)

_INGESTOR_CLASSES: dict[str, type[BaseBillingIngestor]] = {
    "aws": AWSBillingIngestor,
    "azure": AzureBillingIngestor,
}

_AWS_SIGNATURES = set(AWSBillingIngestor.required_columns) | set(AWS_COLUMN_ALIASES.keys())
_AZURE_SIGNATURES = set(AzureBillingIngestor.required_columns) | set(AZURE_COLUMN_ALIASES.keys())


def detect_provider(columns: Iterable[str]) -> str:
    """Infer cloud provider ('aws' or 'azure') from billing export column names."""
    col_set = {str(c).strip() for c in columns}
    aws_score = len(col_set & _AWS_SIGNATURES)
    azure_score = len(col_set & _AZURE_SIGNATURES)

    if aws_score == 0 and azure_score == 0:
        raise UnsupportedProviderError(
            "Unable to auto-detect cloud provider from billing columns. "
            f"Pass provider explicitly ({', '.join(SUPPORTED_PROVIDERS)})."
        )
    if aws_score == azure_score:
        raise UnsupportedProviderError(
            "Ambiguous billing columns matched both AWS and Azure signatures. "
            "Pass provider explicitly."
        )
    return "aws" if aws_score > azure_score else "azure"


def get_ingestor(provider: str) -> BaseBillingIngestor:
    """Instantiate the ingestor for a supported cloud provider."""
    normalized = provider.strip().lower()
    if normalized not in _INGESTOR_CLASSES:
        raise UnsupportedProviderError(
            f"Unsupported provider '{provider}'. Supported: {', '.join(SUPPORTED_PROVIDERS)}"
        )
    return _INGESTOR_CLASSES[normalized]()


def ingest_billing_file(path: str | Path, provider: str | None = None) -> IngestionResult:
    """Load, detect (if omitted), and validate an AWS or Azure billing file."""
    df = read_tabular_file(path)
    resolved_provider = provider.strip().lower() if provider else detect_provider(df.columns)
    ingestor = get_ingestor(resolved_provider)
    return ingestor.ingest_dataframe(df, source_path=path)


__all__ = [
    "AWSBillingIngestor",
    "AzureBillingIngestor",
    "BaseBillingIngestor",
    "BillingSchemaError",
    "IngestionMetadata",
    "IngestionResult",
    "SUPPORTED_PROVIDERS",
    "UnsupportedProviderError",
    "detect_provider",
    "get_ingestor",
    "ingest_billing_file",
]
