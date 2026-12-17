
import pandas as pd
import pytest

from finopsflow.analytics.anomaly_detection import detect_anomalies


def test_detect_high_spending():
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 100]
    })

    result = detect_anomalies(data)

    assert len(result) == 1
    assert result.iloc[0]["effective_cost"] == 100
    assert result.iloc[0]["anomaly_status"] == "Unusual Spending"


def test_empty_data():
    data = pd.DataFrame()

    result = detect_anomalies(data)

    assert result.empty


def test_missing_cost_column():
    data = pd.DataFrame({
        "amount": [10, 20, 30]
    })

    with pytest.raises(ValueError):
        detect_anomalies(data)
