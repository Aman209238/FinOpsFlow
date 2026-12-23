
import pandas as pd
import pytest

from finopsflow.analytics.anomaly_detection import (
    detect_anomalies,
    detect_grouped_anomalies
)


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


def test_anomaly_includes_severity_and_deviation():
    data = pd.DataFrame({
        "EffectiveCost": [10, 11, 12, 13, 14, 15, 16, 100]
    })

    result = detect_anomalies(data, cost_column="EffectiveCost")

    assert not result.empty
    assert "baseline_cost" in result.columns
    assert "deviation_percentage" in result.columns
    assert "anomaly_severity" in result.columns
    assert result.iloc[0]["anomaly_severity"] == "Critical"


def test_negative_credits_are_not_detected_as_anomalies():
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 100, -50]
    })

    result = detect_anomalies(data)

    assert -50 not in result["effective_cost"].values


def test_provider_wise_anomaly_detection():
    data = pd.DataFrame({
        "ProviderName": [
            "AWS", "AWS", "AWS", "AWS",
            "Azure", "Azure", "Azure", "Azure"
        ],
        "EffectiveCost": [10, 11, 12, 100, 10, 11, 12, 13]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns=("ProviderName",)
    )

    assert len(result) == 1
    assert result.iloc[0]["ProviderName"] == "AWS"
    assert result.iloc[0]["EffectiveCost"] == 100


def test_service_wise_anomaly_detection():
    data = pd.DataFrame({
        "ServiceName": [
            "EC2", "EC2", "EC2", "EC2",
            "S3", "S3", "S3", "S3"
        ],
        "EffectiveCost": [10, 11, 12, 100, 20, 21, 22, 23]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns=("ServiceName",)
    )

    assert len(result) == 1
    assert result.iloc[0]["ServiceName"] == "EC2"
    assert result.iloc[0]["EffectiveCost"] == 100


def test_resource_wise_anomaly_detection():
    data = pd.DataFrame({
        "ResourceId": [
            "VM-1", "VM-1", "VM-1", "VM-1",
            "VM-2", "VM-2", "VM-2", "VM-2"
        ],
        "EffectiveCost": [10, 11, 12, 100, 20, 21, 22, 23]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns=("ResourceId",)
    )

    assert len(result) == 1
    assert result.iloc[0]["ResourceId"] == "VM-1"
    assert result.iloc[0]["EffectiveCost"] == 100


def test_missing_grouping_column():
    data = pd.DataFrame({
        "EffectiveCost": [10, 20, 30, 40]
    })

    with pytest.raises(ValueError):
        detect_grouped_anomalies(
            data,
            cost_column="EffectiveCost",
            group_columns=("ProviderName",)
        )


def test_insufficient_group_size():
    data = pd.DataFrame({
        "ProviderName": ["AWS", "AWS", "AWS"],
        "EffectiveCost": [10, 20, 30]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns=("ProviderName",)
    )

    assert result.empty


def test_invalid_min_group_size():
    data = pd.DataFrame({
        "ProviderName": ["AWS", "AWS", "AWS", "AWS"],
        "EffectiveCost": [10, 20, 30, 40]
    })

    with pytest.raises(ValueError):
        detect_grouped_anomalies(
            data,
            cost_column="EffectiveCost",
            group_columns=("ProviderName",),
            min_group_size=2
        )


def test_all_invalid_costs_return_empty_dataframe():
    data = pd.DataFrame({
        "effective_cost": ["invalid", "unknown", "N/A"]
    })

    result = detect_anomalies(data)

    assert result.empty


def test_fewer_than_four_positive_costs_return_empty_dataframe():
    data = pd.DataFrame({
        "effective_cost": [100, 200, -50]
    })

    result = detect_anomalies(data)

    assert result.empty


def test_grouped_anomalies_empty_data():
    data = pd.DataFrame()

    result = detect_grouped_anomalies(data)

    assert result.empty


def test_grouped_anomalies_missing_cost_column():
    data = pd.DataFrame({
        "ProviderName": ["AWS", "AWS", "AWS", "AWS"]
    })

    with pytest.raises(ValueError):
        detect_grouped_anomalies(data)


def test_group_columns_as_string():
    data = pd.DataFrame({
        "ProviderName": ["AWS"] * 5,
        "EffectiveCost": [100, 110, 120, 130, 1000]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns="ProviderName"
    )

    assert not result.empty
    assert set(result["detection_scope"]) == {"ProviderName"}


def test_high_sensitivity_detects_more_anomalies():
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 21]
    })

    high_sensitivity = detect_anomalies(
        data, iqr_multiplier=1.5
    )
    low_sensitivity = detect_anomalies(
        data, iqr_multiplier=3.0
    )

    assert len(high_sensitivity) == 1
    assert low_sensitivity.empty


def test_medium_sensitivity():
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 22.5]
    })

    result = detect_anomalies(
        data, iqr_multiplier=2.0
    )

    assert len(result) == 1


def test_grouped_anomaly_detection_custom_sensitivity():
    data = pd.DataFrame({
        "ProviderName": ["AWS"] * 8,
        "EffectiveCost": [10, 11, 12, 13, 14, 15, 16, 20]
    })

    result = detect_grouped_anomalies(
        data,
        cost_column="EffectiveCost",
        group_columns="ProviderName",
        iqr_multiplier=3.0
    )

    assert result.empty


@pytest.mark.parametrize(
    "multiplier", [0, -1, float("inf"), float("nan")]
)
def test_invalid_iqr_multiplier(multiplier):
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 100]
    })

    with pytest.raises(ValueError):
        detect_anomalies(data, iqr_multiplier=multiplier)


def test_grouped_detection_rejects_invalid_multiplier():
    data = pd.DataFrame({
        "ProviderName": ["AWS"] * 4,
        "EffectiveCost": [10, 11, 12, 100]
    })

    with pytest.raises(ValueError):
        detect_grouped_anomalies(
            data,
            iqr_multiplier=0
        )


@pytest.mark.parametrize("multiplier", ["invalid", None])
def test_invalid_iqr_multiplier_type(multiplier):
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, 100]
    })

    with pytest.raises(ValueError):
        detect_anomalies(data, iqr_multiplier=multiplier)


@pytest.mark.parametrize("multiplier", ["invalid", None])
def test_grouped_detection_rejects_invalid_multiplier_type(multiplier):
    data = pd.DataFrame({
        "ProviderName": ["AWS"] * 4,
        "EffectiveCost": [10, 11, 12, 100]
    })

    with pytest.raises(ValueError):
        detect_grouped_anomalies(data, iqr_multiplier=multiplier)

def test_infinite_cost_values_are_ignored():
    data = pd.DataFrame({
        "effective_cost": [10, 11, 12, 13, 14, 15, 16, float("inf")]
    })

    result = detect_anomalies(data)

    assert result.empty


def test_empty_group_columns_raise_value_error():
    data = pd.DataFrame({
        "ProviderName": ["AWS"] * 5,
        "EffectiveCost": [10, 11, 12, 13, 100]
    })

    with pytest.raises(ValueError, match="group_columns"):
        detect_grouped_anomalies(
            data,
            cost_column="EffectiveCost",
            group_columns=()
        )