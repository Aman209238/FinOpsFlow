
"""Advanced anomaly detection for FinOpsFlow."""

import numpy as np
import pandas as pd


def detect_anomalies(
    data,
    cost_column="effective_cost",
    iqr_multiplier=1.5
):
    """Detect unusual cloud spending using configurable IQR analysis."""

    # Validate sensitivity multiplier.
    if (
        not isinstance(iqr_multiplier, (int, float, np.integer, np.floating))
        or not np.isfinite(iqr_multiplier)
        or iqr_multiplier <= 0
    ):
        raise ValueError("iqr_multiplier must be a positive finite number.")

    if data is None or data.empty:
        return pd.DataFrame()

    if cost_column not in data.columns:
        raise ValueError(f"Required column '{cost_column}' not found.")

    df = data.copy()

    df[cost_column] = pd.to_numeric(
        df[cost_column], errors="coerce"
    )

    df = df[
        np.isfinite(df[cost_column])
    ].copy()

    if df.empty:
        return pd.DataFrame()

    # Ignore negative credits and zero-cost records.
    positive_costs = df.loc[df[cost_column] > 0, cost_column]

    if len(positive_costs) < 4:
        return pd.DataFrame()

    q1 = positive_costs.quantile(0.25)
    q3 = positive_costs.quantile(0.75)
    iqr = q3 - q1

    lower_limit = max(0, q1 - (iqr_multiplier * iqr))
    upper_limit = q3 + (iqr_multiplier * iqr)

    anomalies = df[
        (df[cost_column] > upper_limit) |
        ((df[cost_column] > 0) & (df[cost_column] < lower_limit))
    ].copy()

    if anomalies.empty:
        return anomalies

    anomalies["anomaly_status"] = "Unusual Spending"

    anomalies["anomaly_reason"] = np.where(
        anomalies[cost_column] > upper_limit,
        "High spending",
        "Unusually low spending"
    )

    baseline = positive_costs.median()

    anomalies["baseline_cost"] = baseline

    anomalies["deviation_percentage"] = (
        (anomalies[cost_column] - baseline).abs()
        / baseline * 100
        if baseline > 0 else 0
    )

    anomalies["anomaly_severity"] = pd.cut(
        anomalies["deviation_percentage"],
        bins=[-np.inf, 50, 100, 200, np.inf],
        labels=["Low", "Medium", "High", "Critical"]
    ).astype(str)

    return anomalies.reset_index(drop=True)


def detect_grouped_anomalies(
    data,
    cost_column="EffectiveCost",
    group_columns=("ProviderName",),
    min_group_size=4,
    iqr_multiplier=1.5
):
    """Detect anomalies using separate configurable baselines for each group."""

    # Validate sensitivity multiplier.
    if (
        not isinstance(iqr_multiplier, (int, float, np.integer, np.floating))
        or not np.isfinite(iqr_multiplier)
        or iqr_multiplier <= 0
    ):
        raise ValueError("iqr_multiplier must be a positive finite number.")

    if data is None or data.empty:
        return pd.DataFrame()

    if cost_column not in data.columns:
        raise ValueError(f"Required column '{cost_column}' not found.")

    if isinstance(group_columns, str):
        group_columns = (group_columns,)

    if not group_columns:
        raise ValueError("group_columns must contain at least one column.")

    missing_columns = [
        column for column in group_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Grouping columns not found: {missing_columns}"
        )

    if min_group_size < 4:
        raise ValueError("min_group_size must be at least 4.")

    grouped = data.groupby(
        group_columns[0] if len(group_columns) == 1 else list(group_columns),
        dropna=False,
        sort=False
    )

    results = []

    for group_values, group_data in grouped:
        valid_costs = pd.to_numeric(
            group_data[cost_column], errors="coerce"
        )

        if (valid_costs > 0).sum() < min_group_size:
            continue

        anomalies = detect_anomalies(
            group_data,
            cost_column=cost_column,
            iqr_multiplier=iqr_multiplier
        )

        if not anomalies.empty:
            anomalies["detection_scope"] = ", ".join(group_columns)
            results.append(anomalies)

    if not results:
        return pd.DataFrame()

    return pd.concat(results, ignore_index=True)
