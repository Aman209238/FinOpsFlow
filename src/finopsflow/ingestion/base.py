"""Core ingestion types, validation errors, and base reader utilities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd

SUPPORTED_PROVIDERS: tuple[str, ...] = ("aws", "azure")


class BillingSchemaError(ValueError):
    """Raised when a billing file is empty or missing required columns."""


class UnsupportedProviderError(ValueError):
    """Raised when a cloud provider cannot be detected or is unsupported."""


@dataclass(frozen=True)
class IngestionMetadata:
    """Metadata captured when a raw billing file is ingested."""

    provider: str
    source_path: Path
    row_count: int
    ingested_at_utc: datetime


@dataclass
class IngestionResult:
    """Container holding an ingested billing DataFrame and its metadata."""

    data: pd.DataFrame
    metadata: IngestionMetadata


def read_tabular_file(path: str | Path) -> pd.DataFrame:
    """Load a CSV (plain or gzipped) or Parquet billing export into a DataFrame."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Billing file not found: {file_path}")

    suffixes = [s.lower() for s in file_path.suffixes]
    if not suffixes:
        raise BillingSchemaError(f"Cannot infer file format without extension: {file_path}")

    if suffixes[-1] in {".parquet", ".pq"}:
        df = pd.read_parquet(file_path)
    elif suffixes[-1] == ".csv" or suffixes[-2:] == [".csv", ".gz"]:
        df = pd.read_csv(file_path, low_memory=False)
    else:
        raise BillingSchemaError(
            f"Unsupported billing file format '{''.join(suffixes)}'. Expected CSV or Parquet."
        )

    if df.empty:
        raise BillingSchemaError(f"Billing file is empty: {file_path}")

    df.columns = [str(col).strip() for col in df.columns]
    return df


def validate_required_columns(
    df: pd.DataFrame,
    required_columns: Iterable[str],
    provider: str,
) -> None:
    """Ensure all required provider columns exist in the DataFrame."""
    missing = sorted(set(required_columns) - set(df.columns))
    if missing:
        raise BillingSchemaError(
            f"Missing required {provider.upper()} billing columns: {', '.join(missing)}"
        )


def coerce_numeric_columns(df: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """Coerce numeric billing columns to float64, rejecting non-numeric non-null values."""
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            continue
        series = out[col]
        converted = pd.to_numeric(series, errors="coerce")
        invalid_mask = series.notna() & (series.astype(str).str.strip() != "") & converted.isna()
        if invalid_mask.any():
            bad_val = series[invalid_mask].iloc[0]
            raise BillingSchemaError(
                f"Column '{col}' contains non-numeric value: {bad_val!r}"
            )
        out[col] = converted.astype("float64")
    return out


def coerce_datetime_columns(df: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """Parse timestamp columns into timezone-aware UTC datetimes."""
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            continue
        series = out[col]
        parsed = pd.to_datetime(series, utc=True, errors="coerce")
        invalid_mask = series.notna() & (series.astype(str).str.strip() != "") & parsed.isna()
        if invalid_mask.any():
            bad_val = series[invalid_mask].iloc[0]
            raise BillingSchemaError(
                f"Column '{col}' contains unparseable datetime value: {bad_val!r}"
            )
        out[col] = parsed
    return out


class BaseBillingIngestor:
    """Base ingestor handling file loading, column validation, and type coercion."""

    provider: str = ""
    required_columns: tuple[str, ...] = ()
    numeric_columns: tuple[str, ...] = ()
    datetime_columns: tuple[str, ...] = ()

    def _prepare_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Hook for subclasses to map provider column aliases before validation."""
        return df

    def _post_process(self, df: pd.DataFrame) -> pd.DataFrame:
        """Hook for subclasses to apply provider-specific cleanup after typing."""
        return df

    def ingest_dataframe(self, df: pd.DataFrame, source_path: str | Path = "<memory>") -> IngestionResult:
        """Validate and type-coerce an already-loaded billing DataFrame."""
        if df.empty:
            raise BillingSchemaError(f"{self.provider.upper()} billing DataFrame is empty.")

        prepared = self._prepare_columns(df.copy())
        prepared.columns = [str(col).strip() for col in prepared.columns]
        validate_required_columns(prepared, self.required_columns, self.provider)
        prepared = coerce_datetime_columns(prepared, self.datetime_columns)
        prepared = coerce_numeric_columns(prepared, self.numeric_columns)
        prepared = self._post_process(prepared)

        metadata = IngestionMetadata(
            provider=self.provider,
            source_path=Path(source_path),
            row_count=len(prepared),
            ingested_at_utc=datetime.now(timezone.utc),
        )
        return IngestionResult(data=prepared, metadata=metadata)

    def ingest(self, source: str | Path) -> IngestionResult:
        """Read a billing file from disk and return validated IngestionResult."""
        df = read_tabular_file(source)
        return self.ingest_dataframe(df, source_path=source)
