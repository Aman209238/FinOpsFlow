"""Interactive dashboard for FinOpsFlow."""

from __future__ import annotations

import logging
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ..models.cloud_cost import CostRecord, CostSummary, CostGranularity
from ..models.unit_economics import (
    UnitEconomicsResult,
    UnitEconomicsMetric,
    UnitEconomicsReport,
)
from ..analytics.cost_analysis import CostAnalyzer

logger = logging.getLogger(__name__)


class CostChartBuilder:
    """Builder for cost visualization charts."""

    @staticmethod
    def provider_pie_chart(
        analyzer: CostAnalyzer,
        title: str = "Cost Distribution by Provider",
    ) -> go.Figure:
        """Create pie chart of costs by provider."""
        costs = analyzer.cost_by_provider()
        if not costs:
            fig = go.Figure()
            fig.add_annotation(
                text="No data available",
                x=0.5, y=0.5,
                showarrow=False,
            )
            return fig

        labels = [k.replace("_", " ").title() for k in costs.keys()]
        values = list(costs.values())

        fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
        fig.update_layout(title_text=title, showlegend=True)
        return fig

    @staticmethod
    def service_bar_chart(
        analyzer: CostAnalyzer,
        top_n: int = 10,
        title: str = "Top Services by Cost",
    ) -> go.Figure:
        """Create bar chart of costs by service."""
        costs = analyzer.cost_by_service()
        if not costs:
            fig = go.Figure()
            fig.add_annotation(
                text="No data available",
                x=0.5, y=0.5,
                showarrow=False,
            )
            return fig

        sorted_costs = sorted(costs.items(), key=lambda x: x[1], reverse=True)[:top_n]
        labels = [c.replace("_", " ").title() for c, _ in sorted_costs]
        values = [v for _, v in sorted_costs]

        fig = go.Figure(data=[go.Bar(x=labels, y=values, orientation="v")])
        fig.update_layout(
            title_text=title,
            xaxis_tickangle=-45,
            showlegend=False,
        )
        return fig

    @staticmethod
    def resource_type_chart(
        analyzer: CostAnalyzer,
        title: str = "Cost by Resource Type",
    ) -> go.Figure:
        """Create bar chart of costs by resource type."""
        costs = analyzer.cost_by_resource_type()
        if not costs:
            fig = go.Figure()
            fig.add_annotation(
                text="No data available",
                x=0.5, y=0.5,
                showarrow=False,
            )
            return fig

        sorted_costs = sorted(costs.items(), key=lambda x: x[1], reverse=True)
        labels = [c.replace("_", " ").title() for c, _ in sorted_costs]
        values = [v for _, v in sorted_costs]

        fig = go.Figure(data=[go.Bar(x=labels, y=values, orientation="v")])
        fig.update_layout(
            title_text=title,
            xaxis_tickangle=-45,
            showlegend=False,
        )
        return fig

    @staticmethod
    def monthly_trend_chart(
        analyzer: CostAnalyzer,
        title: str = "Monthly Cost Trend",
    ) -> go.Figure:
        """Create line chart of monthly cost trend."""
        monthly = analyzer.monthly_cost_trend()
        if not monthly:
            fig = go.Figure()
            fig.add_annotation(
                text="No data available",
                x=0.5, y=0.5,
                showarrow=False,
            )
            return fig

        months = [
            m.strftime("%Y-%m") for m in sorted(monthly.keys(), key=lambda x: x)]
        values = [float(monthly[m]) for m in sorted(monthly.keys(), key=lambda x: x)]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=months,
            y=values,
            mode='lines+markers',
            line=dict(color='royalblue', width=2),
            fill='tonexty',
        ))
        fig.update_layout(
            title_text=title,
            xaxis_title="Month",
            yaxis_title="Cost (USD)",
            hovermode='x unified',
        )
        return fig

    @staticmethod
    def tag_pareto_chart(
        analyzer: CostAnalyzer,
        title: str = "Cost by Tag (Pareto Chart)",
    ) -> go.Figure:
        """Create Pareto chart by tag."""
        # This is a simplified version - full Pareto would sort by cumulative %
        tag_costs = analyzer.cost_by_tag("environment")  # or any tag
        if not tag_costs:
            fig = go.Figure()
            fig.add_annotation(
                text="No tag data available",
                x=0.5, y=0.5,
                showarrow=False,
            )
            return fig

        sorted_tags = sorted(tag_costs.items(), key=lambda x: x[1], reverse=True)
        tags = [t.replace("_", " ").title() for t, _ in sorted_tags]
        costs = [v for _, v in sorted_tags]

        # Calculate cumulative line
        cumulative = []
        running_total = 0
        for cost in costs:
            running_total += cost
            cumulative.append(running_total)

        total = cumulative[-1] if cumulative else 0

        fig = go.Figure()

        # Bar chart
        fig.add_trace(go.Bar(
            x=tags,
            y=costs,
            name="Cost",
            marker_color="royalblue",
        ))

        # Line for cumulative
        fig.add_trace(go.Scatter(
            x=tags,
            y=cumulative,
            mode='lines+markers',
            name='Cumulative',
            yaxis='y2',
            line=dict(color='red', width=2),
        ))

        fig.update_layout(
            title_text=title,
            xaxis_tickangle=-45,
            yaxis=dict(
                title="Cost (USD)",
                side="left",
            ),
            yaxis2=dict(
                title="Cumulative Cost (USD)",
                side="right",
                overlaying="y",
            ),
            height=500,
        )

        return fig


class UnitEconomicsDashboard:
    """Dashboard for unit economics metrics."""

    def __init__(
        self,
        records: List[CostRecord],
        report: UnitEconomicsReport,
    ):
        self.records = records
        self.report = report
        self.analyzer = CostAnalyzer(records)

    def render(self):
        """Render the dashboard."""
        st.title("💰 FinOpsFlow: Cloud Cost Intelligence Dashboard")
        st.caption("Cloud Cost Intelligence & Unit Economics Engine")

        # Overview metrics
        self._render_overview_metrics()

        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Cost Analysis",
            "📈 Unit Economics",
            "🔍 Allocation",
            "📋 Reports",
        ])

        with tab1:
            self._render_cost_analysis()
        with tab2:
            self._render_unit_economics()
        with tab3:
            self._render_allocation()
        with tab4:
            self._render_reports()

    def _render_overview_metrics(self):
        """Render overview key metrics."""
        col1, col2, col3, col4 = st.columns(4)

        total_cost = self.analyzer.total_cost()
        with col1:
            st.metric(
                label="Total Cost",
                value=f"${total_cost:,.2f}",
                help="Total cloud costs across all providers",
            )

        with col2:
            avg_cost = self.analyzer.avg_cost_per_unit(
                UnitEconomicsMetric.COST_PER_GB_STORAGE
            )
            if avg_cost:
                st.metric(
                    label="Avg Cost/GB Storage",
                    value=f"${avg_cost:.4f}",
                )
            else:
                st.metric(label="Avg Cost/GB Storage", value="N/A")

        with col3:
            # Count records
            st.metric(
                label="Cost Records",
                value=len(self.records),
                help="Number of cost records in the dataset",
            )

        with col4:
            providers = len(self.analyzer.cost_by_provider())
            st.metric(
                label="Providers",
                value=providers,
                help="Number of cloud providers",
            )

    def _render_cost_analysis(self):
        """Render cost analysis tab."""
        st.subheader("Cost Analysis")

        # Chart selection
        chart_type = st.selectbox(
            "Select Chart",
            [
                "Cost by Provider (Pie)",
                "Top Services (Bar)",
                "Cost by Resource Type (Bar)",
                "Monthly Trend (Line)",
                "Tag Pareto Chart",
            ],
        )

        chart_builder = CostChartBuilder()

        if chart_type == "Cost by Provider (Pie)":
            fig = chart_builder.provider_pie_chart(self.analyzer)
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Top Services (Bar)":
            top_n = st.slider("Number of services", 5, 20, 10)
            fig = chart_builder.service_bar_chart(self.analyzer, top_n=top_n)
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Cost by Resource Type (Bar)":
            fig = chart_builder.resource_type_chart(self.analyzer)
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Monthly Trend (Line)":
            fig = chart_builder.monthly_trend_chart(self.analyzer)
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Tag Pareto Chart":
            fig = chart_builder.tag_pareto_chart(self.analyzer)
            st.plotly_chart(fig, use_container_width=True)

    def _render_unit_economics(self):
        """Render unit economics tab."""
        st.subheader("Unit Economics")

        # Metric selection
        metric_names = [m.value for m in UnitEconomicsMetric]
        selected_metric = st.selectbox(
            "Select Metric",
            metric_names,
            index=0,
        )

        # Calculate metric
        metric = UnitEconomicsMetric(selected_metric)
        result = self.analyzer._compute_avg_cost_per_unit(
            metric=metric,
        )

        # Display result
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                label="Unit Cost",
                value=f"${result.unit_cost:.4f}",
                help=f"Average cost per unit for {selected_metric}",
            )

        with col2:
            st.metric(
                label="Total Cost",
                value=f"${result.total_cost:,.2f}",
            )

        with col3:
            st.metric(
                label="Unit Count",
                value=f"{result.unit_count:,.0f}",
            )

        # Trend info if available
        if result.trend is not None:
            st.info(
                f"Trend: {result.trend:+.2f}% change from previous period"
            )

        if result.benchmark is not None:
            st.info(
                f"Benchmark: ${result.benchmark:.4f} (industry average)"
            )

    def _render_allocation(self):
        """Render cost allocation tab."""
        st.subheader("Cost Allocation")

        # Allocation rule inputs
        st.write("### Allocation Rules")
        st.caption("Define how costs are distributed across business units")

        # Default rule examples
        if st.checkbox("Use default allocation rules"):
            rules = self._default_allocation_rules()
        else:
            rules = self._custom_allocation_rules()

        if rules:
            total_cost = self.analyzer.total_cost()
            allocations = self.analyzer.allocate_costs(rules, total_cost)

            st.write("### Allocation Results")
            for bu_id, amount in allocations.items():
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**{bu_id}**: ${amount:,.2f}")
                with col2:
                    pct = (amount / total_cost * 100) if total_cost > 0 else 0
                    st.caption(f"{pct:.1f}%")

            # Show percentages
            st.write("### Percentage Distribution")
            pct_allocations = {
                k: (v / total_cost * 100 if total_cost > 0 else 0)
                for k, v in allocations.items()
            }
            fig = go.Figure(data=[go.Pie(
                labels=list(pct_allocations.keys()),
                values=list(pct_allocations.values()),
                hole=0.3,
            )])
            st.plotly_chart(fig, use_container_width=True)

    def _default_allocation_rules(self) -> list:
        """Return default allocation rules."""
        from ..models.unit_economics import AllocationRule, AllocationMethod

        rules = [
            AllocationRule(
                id="rule-1",
                name="Shared Infrastructure",
                source_cost_category="shared",
                target_business_units=["finance", "engineering", "operations"],
                method=AllocationMethod.PROPORTIONAL,
            ),
            AllocationRule(
                id="rule-2",
                name="Development Computing",
                source_cost_category="compute",
                target_business_units=["engineering"],
                method=AllocationMethod.DIRECT,
            ),
        ]
        return rules

    def _custom_allocation_rules(self) -> list:
        """Return empty custom rules list."""
        return []

    def _render_reports(self):
        """Render reports tab."""
        st.subheader("Generated Reports")

        # Cost summary report
        summary = self.analyzer.cost_summary()
        with st.expander("Cost Summary", expanded=False):
            st.write(f"**Period**: {summary.period_start.strftime('%Y-%m-%d')} to "
                    f"{summary.period_end.strftime('%Y-%m-%d')}")
            st.write(f"**Total Cost**: ${summary.total_cost:,.2f} {summary.currency}")
            st.write(f"**Record Count**: {summary.record_count}")

        # Unit economics report
        with st.expander("Unit Economics Report", expanded=False):
            if self.report.metrics:
                for metric_result in self.report.metrics:
                    st.write(f"**{metric_result.metric.value}**:")
                    st.write(f"  - Unit Cost: ${metric_result.unit_cost:.4f}")
                    st.write(f"  - Total Cost: ${metric_result.total_cost:,.2f}")
                    st.write(f"  - Units: {metric_result.unit_count:,.0f}")
                    if metric_result.trend is not None:
                        st.write(f"  - Trend: {metric_result.trend:+.2f}%")
            else:
                st.write("No unit economics metrics calculated yet.")

        # Export options
        st.write("### Export")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Export Cost Data as CSV"):
                import csv
                import io
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(["provider", "account_id", "resource_type",
                                "service_name", "unblended_cost", "currency",
                                "billing_period_start", "billing_period_end"])
                for record in self.records:
                    writer.writerow([
                        record.provider.value,
                        record.account_id,
                        record.resource_type,
                        record.service_name,
                        float(record.unblended_cost),
                        record.currency.value,
                        record.billing_period_start,
                        record.billing_period_end,
                    ])
                st.download_button(
                    label="Download CSV",
                    data=output.getvalue(),
                    file_name="finopsflow_cost_data.csv",
                    mime="text/csv",
                )
        with col2:
            if st.button("Export Unit Economics Report"):
                # Generate summary text
                summary_text = self._generate_report_text()
                st.download_button(
                    label="Download Text",
                    data=summary_text,
                    file_name="unit_economics_report.txt",
                    mime="text/plain",
                )

    def _generate_report_text(self) -> str:
        """Generate text report of unit economics."""
        lines = [
            "=" * 60,
            "FinOpsFlow Unit Economics Report",
            "=" * 60,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"Business Unit: {self.report.business_unit_id}",
            f"Period: {self.report.period_start.strftime('%Y-%m-%d')} to "
            f"{self.report.period_end.strftime('%Y-%m-%d')}",
            f"Currency: {self.report.currency}",
            "",
            "-" * 60,
        ]

        for metric_result in self.report.metrics:
            lines.extend([
                "",
                f"Metric: {metric_result.metric.value}",
                f"  Unit Cost: ${metric_result.unit_cost:.4f}",
                f"  Total Cost: ${metric_result.total_cost:,.2f}",
                f"  Units: {metric_result.unit_count:,.0f}",
                f"  Period: {metric_result.period_start.strftime('%Y-%m-%d')} to "
                f"{metric_result.period_end.strftime('%Y-%m-%d')}",
            ])

        lines.extend([
            "",
            "-" * 60,
            f"Total Allocated Cost: ${self.report.total_allocated_cost:,.2f}",
            "=" * 60,
        ])

        return "\n".join(lines)