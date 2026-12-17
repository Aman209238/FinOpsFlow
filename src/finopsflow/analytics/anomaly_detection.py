"""Anomaly detection module for FinOpsFlow."""

import pandas as pd


def detect_anomalies(data, cost_column="effective_cost"):
    """Detect unusual cloud spending using the IQR method."""

    if data is None or data.empty:
        return pd.DataFrame()

    if cost_column not in data.columns:
        raise ValueError(
            f"Required column '{cost_column}' not found."
        )

    df = data.copy()

    df[cost_column] = pd.to_numeric(
        df[cost_column], errors="coerce"
    )

    df = df.dropna(subset=[cost_column])

    if df.empty:
        return pd.DataFrame()

    q1 = df[cost_column].quantile(0.25)
    q3 = df[cost_column].quantile(0.75)

    iqr = q3 - q1

    lower_limit = q1 - (1.5 * iqr)
    upper_limit = q3 + (1.5 * iqr)

    anomalies = df[
        (df[cost_column] < lower_limit) |
        (df[cost_column] > upper_limit)
    ].copy()

    anomalies["anomaly_status"] = "Unusual Spending"

    anomalies["anomaly_reason"] = anomalies[
        cost_column
    ].apply(
        lambda cost: (
            "High spending"
            if cost > upper_limit
            else "Unusually low spending"
        )
    )

    return anomalies