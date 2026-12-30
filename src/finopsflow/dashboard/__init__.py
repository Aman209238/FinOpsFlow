"""Dashboard module for FinOpsFlow interactive reports."""

from typing import Any, Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st
from .dashboard import CostChartBuilder, UnitEconomicsDashboard
from ..models.cloud_cost import CostRecord, CostSummary
from ..models.unit_economics import (
    UnitEconomicsResult,
    UnitEconomicsMetric,
    UnitEconomicsReport,
)

__all__ = [
    "CostChartBuilder",
    "UnitEconomicsDashboard",
    "create_dashboard",
]


def create_dashboard(
    records: List[CostRecord],
    report: Optional[UnitEconomicsReport] = None,
) -> None:
    """Create and launch the FinOpsFlow Streamlit dashboard."""
    st.set_page_config(
        page_title="FinOpsFlow: Cloud Cost Intelligence",
        page_icon="💰",
        layout="wide",
    )

    # Initialize session state
    if "records" not in st.session_state:
        st.session_state.records = records

    if report is None:
        from ..analytics.cost_analysis import CostAnalyzer
        analyzer = CostAnalyzer(records)
        report = analyzer.cost_summary()

    dashboard = UnitEconomicsDashboard(records, report)
    dashboard.render()