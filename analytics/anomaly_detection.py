"""Anomaly Detection Module for FinOpsFlow.

Detects unusual cloud spending patterns using statistical methods and ML.
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class AnomalyDetector:
    """Detect anomalies in cloud cost data."""

    def __init__(self, contamination: float = 0.1, threshold: float = 2.0):
        self.contamination = contamination
        self.threshold = threshold
        self.is_fitted = False

    def detect_spike_anomalies(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        cost_col: str = 'cost',
        group_col: Optional[str] = None
    ) -> pd.DataFrame:
        """Detect cost spikes using Z-score method.

        Args:
            df: DataFrame with cost data
            date_col: Name of date column
            cost_col: Name of cost column
            group_col: Optional column to group by (e.g., service, account)

        Returns:
            DataFrame with anomaly flags
        """
        result_df = df.copy()

        if group_col:
            results = []
            for name, group in result_df.groupby(group_col):
                group_result = self._detect_spike_single(group, date_col, cost_col)
                group_result[group_col] = name
                results.append(group_result)
            result_df = pd.concat(results, ignore_index=True)
        else:
            result_df = self._detect_spike_single(result_df, date_col, cost_col)

        return result_df

    def _detect_spike_single(
        self,
        group: pd.DataFrame,
        date_col: str,
        cost_col: str
    ) -> pd.DataFrame:
        """Detect spikes for a single group."""
        group = group.sort_values(date_col)

        rolling_mean = group[cost_col].rolling(
            window=7, min_periods=1, center=True
        ).mean()
        rolling_std = group[cost_col].rolling(
            window=7, min_periods=1, center=True
        ).std()

        rolling_std = rolling_std.replace(0, np.nan).fillna(method='ffill').fillna(
            group[cost_col].std() or 1
        )

        z_scores = np.abs((group[cost_col] - rolling_mean) / rolling_std)
        group = group.copy()
        group['z_score'] = z_scores
        group['is_anomaly'] = z_scores > self.threshold

        return group

    def detect_isolation_forest(
        self,
        df: pd.DataFrame,
        feature_cols: List[str],
        contamination: float = 0.1
    ) -> Tuple[pd.DataFrame, Dict]:
        """Detect anomalies using Isolation Forest algorithm.

        Args:
            df: DataFrame with features
            feature_cols: Columns to use for detection
            contamination: Expected fraction of anomalies

        Returns:
            Tuple of (DataFrame with predictions, model metadata)
        """
        from sklearn.ensemble import IsolationForest

        X = df[feature_cols].fillna(0).values

        model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )

        predictions = model.fit_predict(X)
        scores = model.decision_function(X)

        result_df = df.copy()
        result_df['is_anomaly'] = predictions == -1
        result_df['anomaly_score'] = scores

        self.is_fitted = True

        metadata = {
            'contamination': contamination,
            'n_features': len(feature_cols),
            'features': feature_cols,
            'threshold': np.percentile(scores, contamination * 100)
        }

        return result_df, metadata

    def detect_unexpected_increase(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        cost_col: str = 'cost',
        lookback_days: int = 30,
        increase_threshold: float = 0.5
    ) -> pd.DataFrame:
        """Detect unexpected cost increases compared to historical baseline.

        Args:
            df: DataFrame with cost data
            date_col: Name of date column
            cost_col: Name of cost column
            lookback_days: Number of days to look back for baseline
            increase_threshold: Fractional increase to flag (e.g., 0.5 = 50%)

        Returns:
            DataFrame with expected cost and anomaly flags
        """
        result_df = df.copy().sort_values(date_col)

        baseline_cutoff = result_df[date_col].max() - timedelta(days=lookback_days)
        baseline_mask = result_df[date_col] <= baseline_cutoff

        if baseline_mask.sum() == 0:
            result_df['expected_cost'] = result_df[cost_col]
            result_df['is_anomaly'] = False
            return result_df

        baseline_stats = result_df[baseline_mask].agg({
            cost_col: ['mean', 'std']
        }).values[0]
        baseline_mean, baseline_std = baseline_stats[0], baseline_stats[1] or 1

        result_df['expected_cost'] = baseline_mean
        result_df['pct_increase'] = (
            (result_df[cost_col] - baseline_mean) / baseline_mean
        )
        result_df['z_from_baseline'] = (
            result_df[cost_col] - baseline_mean
        ) / baseline_std
        result_df['is_anomaly'] = (
            (result_df['pct_increase'] > increase_threshold) &
            (result_df[date_col] > baseline_cutoff)
        )

        return result_df


class AnomalySeverity:
    """Calculate severity levels for detected anomalies."""

    @staticmethod
    def get_severity(z_score: float, pct_increase: float) -> str:
        """Determine severity based on anomaly metrics."""
        if z_score > 3 or pct_increase > 1.0:
            return 'critical'
        elif z_score > 2.5 or pct_increase > 0.75:
            return 'high'
        elif z_score > 2 or pct_increase > 0.5:
            return 'medium'
        else:
            return 'low'

    @classmethod
    def annotate_severity(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Add severity column to DataFrame with anomaly data."""
        df = df.copy()

        if 'is_anomaly' in df.columns and 'z_score' in df.columns:
            df['severity'] = df.apply(
                lambda row: cls.get_severity(
                    row.get('z_score', 0),
                    row.get('pct_increase', 0)
                ) if row.get('is_anomaly', False) else 'normal',
                axis=1
            )

        return df


def generate_anomaly_report(
    anomalies_df: pd.DataFrame,
    anomaly_col: str = 'is_anomaly',
    severity_col: str = 'severity'
) -> Dict:
    """Generate summary report of detected anomalies.

    Args:
        anomalies_df: DataFrame with anomaly results
        anomaly_col: Column name for anomaly flag
        severity_col: Column name for severity level

    Returns:
        Dictionary with anomaly summary statistics
    """
    if anomaly_col not in anomalies_df.columns:
        return {'total_anomalies': 0, 'by_severity': {}}

    anomaly_rows = anomalies_df[anomalies_df[anomaly_col] == True]

    by_severity = anomaly_rows[severity_col].value_counts().to_dict() if severity_col in anomalies_df.columns else {}

    return {
        'total_anomalies': len(anomaly_rows),
        'by_severity': by_severity,
        'anomaly_dates': anomaly_rows['date'].dt.strftime('%Y-%m-%d').tolist() if 'date' in anomalies_df.columns else [],
        'avg_increase_pct': anomaly_rows['pct_increase'].mean() if 'pct_increase' in anomalies_df.columns else 0
    }


def detect_cost_bursts(
    df: pd.DataFrame,
    timestamp_col: str = 'timestamp',
    cost_col: str = 'cost',
    window_minutes: int = 15,
    multiplier: float = 5.0,
    service_col: str = 'service'
) -> pd.DataFrame:
    """Detect cost bursts - sudden spikes in spending.

    Args:
        df: DataFrame with cost data
        timestamp_col: Name of timestamp column
        cost_col: Name of cost column
        window_minutes: Window for rolling average
        multiplier: Cost threshold multiplier for burst detection
        service_col: Column for grouping by service

    Returns:
        DataFrame with burst detection results
    """
    result_df = df.copy()
    result_df[timestamp_col] = pd.to_datetime(result_df[timestamp_col])
    result_df = result_df.sort_values([service_col, timestamp_col])

    result_df['rolling_avg'] = result_df.groupby(service_col)[cost_col].transform(
        lambda x: x.rolling(f'{window_minutes}T', min_periods=1).mean()
    )

    baseline = result_df['rolling_avg'].mean()
    threshold = baseline * multiplier

    result_df['is_burst'] = result_df[cost_col] > threshold
    result_df['burst_severity'] = np.where(
        result_df['is_burst'],
        result_df[cost_col] / threshold,
        1.0
    )

    return result_df