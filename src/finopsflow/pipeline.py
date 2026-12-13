"""End-to-end ingestion and FOCUS 1.0 normalization pipeline."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pyarrow as pa

from finopsflow.ingestion import ingest_billing_file
from finopsflow.normalization import (
    combine_focus_tables,
    normalize_to_focus,
    to_unit_economics_dataframe,
    write_focus_parquet,
)
from finopsflow.sample_data import generate_sample_billing_files


@dataclass(frozen=True)
class PipelineSummary:
    """Summary returned after running ingestion and FOCUS normalization."""

    input_files: tuple[Path, ...]
    output_parquet: Path
    total_rows: int
    providers: tuple[str, ...]
    total_billed_cost: float
    total_effective_cost: float
    unit_economics_csv: Path | None = None


def run_pipeline(
    input_paths: Sequence[str | Path],
    output_path: str | Path = "data/processed/focus_billing.parquet",
    provider: str | None = None,
    unit_economics_output: str | Path | None = None,
) -> PipelineSummary:
    """Ingest one or more billing files, normalize to FOCUS 1.0, and write Parquet."""
    if not input_paths:
        raise ValueError("At least one input billing file path is required.")

    tables: list[pa.Table] = []
    providers_seen: list[str] = []
    resolved_inputs: list[Path] = []

    for raw_path in input_paths:
        path = Path(raw_path)
        ingested = ingest_billing_file(path, provider=provider)
        focus_table = normalize_to_focus(ingested)
        tables.append(focus_table)
        providers_seen.append(ingested.metadata.provider)
        resolved_inputs.append(path)

    combined = combine_focus_tables(tables)
    written_parquet = write_focus_parquet(combined, output_path)

    ue_path: Path | None = None
    if unit_economics_output is not None:
        ue_path = Path(unit_economics_output)
        ue_path.parent.mkdir(parents=True, exist_ok=True)
        to_unit_economics_dataframe(combined).to_csv(ue_path, index=False)

    df_costs = combined.select(["BilledCost", "EffectiveCost"]).to_pandas()
    return PipelineSummary(
        input_files=tuple(resolved_inputs),
        output_parquet=written_parquet,
        total_rows=combined.num_rows,
        providers=tuple(sorted(set(providers_seen))),
        total_billed_cost=float(df_costs["BilledCost"].sum()),
        total_effective_cost=float(df_costs["EffectiveCost"].sum()),
        unit_economics_csv=ue_path,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="FinOpsFlow Member 2: Ingest AWS/Azure billing files and normalize to FOCUS 1.0."
    )
    parser.add_argument(
        "--inputs",
        nargs="+",
        help="One or more AWS/Azure billing CSV or Parquet files.",
    )
    parser.add_argument(
        "--provider",
        choices=["aws", "azure"],
        default=None,
        help="Optional explicit provider override (auto-detected by default).",
    )
    parser.add_argument(
        "--output",
        default="data/processed/focus_billing.parquet",
        help="Output path for the normalized FOCUS Parquet dataset.",
    )
    parser.add_argument(
        "--unit-economics-output",
        default=None,
        help="Optional CSV path projecting FOCUS records to Member 3's unit economics schema.",
    )
    parser.add_argument(
        "--generate-sample",
        action="store_true",
        help="Generate sample AWS and Azure files in data/sample/ and run the pipeline on them.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for the ingestion and FOCUS normalization pipeline."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    input_paths: list[Path]
    if args.generate_sample:
        aws_sample, azure_sample = generate_sample_billing_files("data/sample")
        input_paths = [aws_sample, azure_sample]
    elif args.inputs:
        input_paths = [Path(p) for p in args.inputs]
    else:
        parser.error("Provide --inputs <files...> or --generate-sample.")
        return 2

    summary = run_pipeline(
        input_paths=input_paths,
        output_path=args.output,
        provider=args.provider,
        unit_economics_output=args.unit_economics_output,
    )
    print(
        f"Normalized {summary.total_rows} rows across {summary.providers} -> {summary.output_parquet} "
        f"(BilledCost={summary.total_billed_cost:.2f}, EffectiveCost={summary.total_effective_cost:.2f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
