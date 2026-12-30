from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet
import io
import pandas as pd
import pytest
import streamlit as st
from finopsflow.ingestion import detect_provider, get_ingestor
from finopsflow.normalization import normalize_to_focus
from finopsflow.analytics.anomaly_detection import detect_anomalies

from pathlib import Path


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
def load_dashboard_functions():
    source = APP_PATH.read_text(encoding="utf-8")

    start = source.index("def make_chart_theme(")
    end = source.index("with st.sidebar:")

    function_code = source[start:end]

    namespace = {
        "pd": pd,
        "io": io,
        "st": st,
        "colors": colors,
        "A4": A4,
        "SimpleDocTemplate": SimpleDocTemplate,
        "Paragraph": Paragraph,
        "Spacer": Spacer,
        "Table": Table,
        "TableStyle": TableStyle,
        "getSampleStyleSheet": getSampleStyleSheet,
        "detect_provider": detect_provider,
        "get_ingestor": get_ingestor,
        "normalize_to_focus": normalize_to_focus,
        "detect_anomalies": detect_anomalies,
    }

    exec(function_code, namespace)

    return namespace
class FakeUploadedFile:
    def __init__(self, name, content):
        self.name = name
        self._content = content

    def getvalue(self):
        return self._content

@pytest.fixture
def dashboard():
    return load_dashboard_functions()


def test_get_currency_single_currency(dashboard):
    data = pd.DataFrame({
        "BillingCurrency": ["USD", "USD", "USD"]
    })

    assert dashboard["get_currency"](data) == "USD"


def test_get_currency_multiple_currencies(dashboard):
    data = pd.DataFrame({
        "BillingCurrency": ["USD", "INR"]
    })

    assert dashboard["get_currency"](data) == "Multiple"


def test_get_currency_missing_column(dashboard):
    data = pd.DataFrame({"EffectiveCost": [100, 200]})

    assert dashboard["get_currency"](data) == "Unknown"


def test_safe_total(dashboard):
    data = pd.DataFrame({
        "EffectiveCost": [100, 200, 300],
        "BillingCurrency": ["USD", "USD", "USD"]
    })

    assert dashboard["safe_total"](data) == 600


def test_safe_total_mixed_currencies(dashboard):
    data = pd.DataFrame({
        "EffectiveCost": [100, 200],
        "BillingCurrency": ["USD", "INR"]
    })

    assert dashboard["safe_total"](data) is None


def test_money_label(dashboard):
    assert dashboard["money_label"](1500, "USD") == "1,500.00 USD"


def test_money_label_mixed_currency(dashboard):
    assert dashboard["money_label"](1500, "Multiple") == "Mixed currencies"


def test_money_label_none(dashboard):
    assert dashboard["money_label"](None, "USD") == "—"


def test_process_billing_files_empty(dashboard):
    with pytest.raises(ValueError, match="No billing records"):
        dashboard["process_billing_files"]([])


def test_generate_pdf_report(dashboard):
    data = pd.DataFrame({
        "DetectedProvider": ["AWS"],
        "ServiceName": ["EC2"],
        "EffectiveCost": [100.0],
        "BillingCurrency": ["USD"]
    })

    pdf = dashboard["generate_pdf_report"](data, "USD")

    assert pdf.startswith(b"%PDF")
def test_process_billing_files_aws_azure(dashboard):
    csv_data = (
        "provider,effective_cost,service_name,currency\n"
        "AWS,100,EC2,USD\n"
        "AWS,200,S3,USD\n"
        "AWS,150,RDS,USD\n"
        "AWS,300,Lambda,USD\n"
        "Azure,120,Virtual Machines,USD\n"
        "Azure,250,Blob Storage,USD\n"
        "Azure,180,SQL Database,USD\n"
        "Azure,400,Functions,USD\n"
    )

    uploaded_file = FakeUploadedFile(
        "cloud_billing.csv",
        csv_data.encode("utf-8")
    )

    data, anomalies, processed_names = dashboard[
        "process_billing_files"
    ]([uploaded_file])

    assert len(data) == 8
    assert set(data["DetectedProvider"]) == {"AWS", "AZURE"}
    assert "EffectiveCost" in data.columns
    assert processed_names == ["cloud_billing.csv"]
    assert isinstance(anomalies, pd.DataFrame)
def test_process_multiple_billing_files(dashboard):
        aws_csv = (
            "provider,effective_cost,service_name,currency\n"
            "AWS,100,EC2,USD\n"
            "AWS,200,S3,USD\n"
            "AWS,150,RDS,USD\n"
            "AWS,300,Lambda,USD\n"
        )

        azure_csv = (
            "provider,effective_cost,service_name,currency\n"
        "Azure,120,VM,USD\n"
            "Azure,250,Blob,USD\n"
            "Azure,180,SQL,USD\n"
            "Azure,400,Functions,USD\n"
        )

        files = [
            FakeUploadedFile("aws.csv", aws_csv.encode("utf-8")),
            FakeUploadedFile("azure.csv", azure_csv.encode("utf-8")),
        ]

        data, anomalies, processed_names = dashboard[
            "process_billing_files"
        ](files)

        assert len(data) == 8
        assert len(processed_names) == 2
        assert set(processed_names) == {"aws.csv", "azure.csv"}
        assert set(data["DetectedProvider"]) == {"AWS", "AZURE"}
def test_process_billing_files_rejects_gcp(dashboard):
    csv_data = (
        "provider,effective_cost,service_name,currency\n"
        "GCP,100,Compute Engine,USD\n"
    )

    uploaded_file = FakeUploadedFile(
        "gcp.csv",
        csv_data.encode("utf-8")
    )

    with pytest.raises(ValueError, match="Unsupported provider"):
        dashboard["process_billing_files"]([uploaded_file])
def test_process_billing_files_invalid_cost(dashboard):
    csv_data = (
        "provider,effective_cost,service_name,currency\n"
        "AWS,invalid,EC2,USD\n"
        "AWS,unknown,S3,USD\n"
    )

    uploaded_file = FakeUploadedFile(
        "invalid_cost.csv",
        csv_data.encode("utf-8")
    )

    with pytest.raises(
        ValueError,
        match="No numeric billing costs"
    ):
        dashboard["process_billing_files"]([uploaded_file])