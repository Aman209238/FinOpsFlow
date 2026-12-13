"""Parquet serialization helpers for normalized FOCUS 1.0 tables."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pyarrow as pa
import pyarrow.parquet as pq

from finopsflow.normalization.focus_schema import validate_focus_table


def combine_focus_tables(tables: Iterable[pa.Table]) -> pa.Table:
    """Concatenate and validate multiple FOCUS PyArrow tables into one table."""
    table_list = list(tables)
    if not table_list:
        raise ValueError("Cannot combine an empty sequence of FOCUS tables.")
    combined = pa.concat_tables(table_list)
    validate_focus_table(combined)
    return combined


def write_focus_parquet(
    table: pa.Table,
    output_path: str | Path,
    compression: str = "snappy",
) -> Path:
    """Validate and persist a FOCUS PyArrow Table as a Parquet file."""
    validate_focus_table(table)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, target, compression=compression)
    return target


def read_focus_parquet(input_path: str | Path) -> pa.Table:
    """Read a Parquet file and verify it satisfies the FOCUS schema."""
    table = pq.read_table(Path(input_path))
    validate_focus_table(table)
    return table
