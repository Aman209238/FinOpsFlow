"""End-to-end tests for sample generation, Parquet export, and CLI pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from finopsflow.normalization import FOCUS_COLUMNS, read_focus_parquet
from finopsflow.pipeline import main, run_pipeline
from finopsflow.sample_data import generate_sample_billing_files


def test_run_pipeline_end_to_end(tmp_path: Path) -> None:
    aws_path, azure_path = generate_sample_billing_files(tmp_path / "sample")
    output_parquet = tmp_path / "processed" / "focus_billing.parquet"
    ue_csv = tmp_path / "processed" / "unit_economics.csv"

    summary = run_pipeline(
        input_paths=[aws_path, azure_path],
        output_path=output_parquet,
        unit_economics_output=ue_csv,
    )

    assert summary.total_rows == 7
    assert summary.providers == ("aws", "azure")
    assert output_parquet.exists()
    assert ue_csv.exists()

    loaded = read_focus_parquet(output_parquet)
    assert loaded.num_rows == 7
    assert loaded.column_names == list(FOCUS_COLUMNS)

    ue_df = pd.read_csv(ue_csv)
    assert len(ue_df) == 7
    assert set(ue_df["provider"]) == {"AWS", "Azure"}
    assert summary.total_billed_cost == pytest.approx(259.5)


def test_cli_generate_sample(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    exit_code = main(
        [
            "--generate-sample",
            "--output",
            "data/processed/focus_billing.parquet",
            "--unit-economics-output",
            "data/processed/unit_economics.csv",
        ]
    )

    assert exit_code == 0
    assert (tmp_path / "data/sample/aws_cur_sample.csv").exists()
    assert (tmp_path / "data/sample/azure_billing_sample.csv").exists()
    assert (tmp_path / "data/processed/focus_billing.parquet").exists()
    assert (tmp_path / "data/processed/unit_economics.csv").exists()
