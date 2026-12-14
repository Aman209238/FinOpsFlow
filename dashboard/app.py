"""FinOpsFlow Dashboard - Cloud Cost Intelligence & Anomaly Detection.

Interactive Streamlit dashboard for cloud cost visualization and anomaly detection.
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import duckdb
from typing import Optional, Dict, Any

# Import local modules
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from analytics.cost_analysis import CostAnalyzer, filter_by_period, calculate_forecast
from analytics.anomaly_detection import (
    AnomalyDetector,
    AnomalySeverity,
    generate_anomaly_report,
    detect_cost_bursts
)
from dashboard.charts import (
    create_spending_trend_chart,
    create_monthly_comparison_chart,
    create_service_breakdown_chart,
    create_provider_comparison_chart,
    create_anomaly_timeline,
    create_forecast_chart,
    create_kpi_cards
)
from dashboard.components import (
    render_kpi_cards,
    render_anomaly_table,
    render_service_breakdown_table,
    render_provider_comparison,
    render_date_range_selector,
    render_provider_filter,
    render_service_filter,
    render_anomaly_threshold_slider,
    render_refresh_button,
    render_insights_section,
    render_data_source_info,
    render_empty_state,
    create_download_button,
    render_tabs
)


# Page configuration
st.set_page_config(
    page_title="FinOpsFlow - Cloud Cost Intelligence",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
    }
</style>
""", unsafe_allow_html=True)


# Configuration
DB_PATH = os.getenv("FINOPSFLOW_DB", "../data/finopsflow.duckdb")
SAMPLE_DATA_PATH = os.getenv("FINOPSFLOW_SAMPLE", "../data/sample_billing.csv")


@st.cache_data(ttl=300)
def load_data(
    start_date: str,
    end_date: str,
    provider: Optional[str] = None,
    services: Optional[list] = None
) -> pd.DataFrame:
    """Load billing data from DuckDB or sample CSV."""
    try:
        # Try to connect to DuckDB
        conn = duckdb.connect(DB_PATH, read_only=True)
        query = f"""
        SELECT *
        FROM billing_data
        WHERE date >= '{start_date}' AND date <= '{end_date}'
        """
        if provider:
            query += f" AND provider = '{provider}'"
        if services:
            svc_str = "','".join(services)
            query += f" AND service IN ('{svc_str}')"
        df = conn.execute(query).df()
        conn.close()
        return df
    except Exception:
        # Fallback to sample data
        return load_sample_data(start_date, end_date, provider, services)


def load_sample_data(
    start_date: str,
    end_date: str,
    provider: Optional[str] = None,
    services: Optional[list] = None
) -> pd.DataFrame:
    """Generate sample billing data for development."""
    np.random.seed(42)

    date_range = pd.date_range(start=start_date, end=end_date, freq='D')

    providers = ['AWS', 'Azure']
    services = [
        'EC2', 'S3', 'RDS', 'Lambda', 'CloudFront',
        'Virtual Machines', 'Blob Storage', 'SQL Database', 'Functions', 'CDN'
    ]

    data = []
    for date in date_range:
        for prov in providers:
            if provider and prov != provider:
                continue
            for svc in services[:5] if prov == 'AWS' else services[5:]:
                if services and svc not in services:
                    continue

                # Base cost with some randomness
                base_cost = np.random.uniform(10, 500)
                # Add weekly pattern
                day_of_week = date.day_of_week
                weekly_factor = 1.3 if day_of_week >= 5 else 1.0
                # Add occasional spikes
                spike = np.random.choice([1, 1, 1, 1, 2, 5], p=[0.7, 0.15, 0.1, 0.03, 0.015, 0.005])

                cost = base_cost * weekly_factor * spike

                data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'provider': prov,
                    'service': svc,
                    'cost': round(cost, 2),
                    'account_id': f'{prov.lower()}-account-1',
                    'user_id': f'user-{np.random.randint(1, 10)}',
                    'api_calls': int(np.random.uniform(100, 10000))
                })

    return pd.DataFrame(data)


def run_anomaly_detection(
    df: pd.DataFrame,
    threshold: float
) -> pd.DataFrame:
    """Run anomaly detection on cost data."""
    detector = AnomalyDetector(threshold=threshold)

    # Daily aggregated data for anomaly detection
    daily = df.groupby('date').agg({
        'cost': 'sum',
        'service': 'first',
        'provider': 'first'
    }).reset_index()

    # Run spike detection
    result = detector.detect_spike_anomalies(
        daily,
        date_col='date',
        cost_col='cost',
        group_col=None
    )

    # Run unexpected increase detection
    result = detector.detect_unexpected_increase(
        result,
        date_col='date',
        cost_col='cost',
        lookback_days=30,
        increase_threshold=0.5
    )

    # Add severity
    result = AnomalySeverity.annotate_severity(result)

    return result


def generate_insights(
    df: pd.DataFrame,
    anomalies_df: pd.DataFrame,
    kpi_data: Dict
) -> list:
    """Generate insights and recommendations."""
    insights = []

    # Total spending insight
    total = kpi_data.get('total_spending', 0)
    avg_daily = kpi_data.get('avg_daily_spend', 0)

    if total > 10000:
        insights.append(f"Total spending of ${total:,.2f} exceeds $10K threshold. Consider reviewing reserved instances.")

    # Trend insight
    trend = kpi_data.get('trend_direction', 'stable')
    if trend == 'increasing':
        insights.append("Spending trend is increasing. Review recent deployments or traffic changes.")
    elif trend == 'decreasing':
        insights.append("Spending trend is decreasing. Good cost optimization!")

    # Anomaly insights
    anomaly_count = len(anomalies_df[anomalies_df.get('is_anomaly', False) == True])
    if anomaly_count > 0:
        insights.append(f"Detected {anomaly_count} anomalies. Review anomaly details tab for specifics.")

    # Service concentration
    if 'service' in df.columns:
        top_service = df.groupby('service')['cost'].sum().idxmax()
        top_pct = df.groupby('service')['cost'].sum().max() / total * 100
        if top_pct > 50:
            insights.append(f"Top service '{top_service}' accounts for {top_pct:.1f}% of spending. Consider diversifying or optimizing.")

    # Provider balance
    if 'provider' in df.columns:
        provider_costs = df.groupby('provider')['cost'].sum()
        if len(provider_costs) == 2:
            max_pct = provider_costs.max() / total * 100
            if max_pct > 80:
                insights.append(f"One provider accounts for {max_pct:.1f}% of costs. Multi-cloud strategy could reduce risk.")

    if not insights:
        insights.append("No significant issues detected. Cloud spending appears normal.")

    return insights


def main():
    """Main dashboard application."""
    # Header
    st.markdown('<h1 class="main-header">💰 FinOpsFlow Dashboard</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Cloud Cost Intelligence & Anomaly Detection</p>', unsafe_allow_html=True)

    # Sidebar - Filters
    with st.sidebar:
        st.header("🔧 Filters")

        # Date range
        st.subheader("📅 Date Range")
        start_date, end_date = render_date_range_selector(default_days=30)

        # Load data
        df = load_data(start_date, end_date)

        if df.empty:
            render_empty_state("No data found for the selected date range.")
            return

        # Provider filter
        st.subheader("☁️ Cloud Provider")
        selected_provider = render_provider_filter(df)

        # Service filter
        st.subheader("⚙️ Services")
        selected_services = render_service_filter(df)

        # Anomaly threshold
        st.subheader("🔍 Anomaly Detection")
        anomaly_threshold = render_anomaly_threshold_slider()

        # Refresh button
        if render_refresh_button():
            st.cache_data.clear()
            st.rerun()

        # Data source info
        render_data_source_info("DuckDB / Sample Data", datetime.now().strftime('%Y-%m-%d %H:%M'))

    # Apply filters
    filtered_df = df.copy()
    if selected_provider:
        filtered_df = filtered_df[filtered_df['provider'] == selected_provider]
    if selected_services:
        filtered_df = filtered_df[filtered_df['service'].isin(selected_services)]

    if filtered_df.empty:
        render_empty_state("No data matches the selected filters.")
        return

    # Initialize analyzers
    analyzer = CostAnalyzer(filtered_df)

    # KPI Cards
    kpi_data = analyzer.get_kpi_summary()
    render_kpi_cards(kpi_data)

    st.markdown("---")

    # Run anomaly detection
    anomaly_df = run_anomaly_detection(filtered_df, anomaly_threshold)
    anomaly_report = generate_anomaly_report(anomaly_df)

    # Tabs
    tab_configs = [
        {
            'label': '📊 Overview',
            'content': lambda: render_overview_tab(filtered_df, analyzer, anomaly_df)
        },
        {
            'label': '📈 Trends',
            'content': lambda: render_trends_tab(filtered_df, analyzer)
        },
        {
            'label': '☁️ Provider Comparison',
            'content': lambda: render_provider_tab(filtered_df, analyzer)
        },
        {
            'label': '⚙️ Service Breakdown',
            'content': lambda: render_service_tab(filtered_df, analyzer)
        },
        {
            'label': '🚨 Anomalies',
            'content': lambda: render_anomalies_tab(anomaly_df, anomaly_report)
        },
        {
            'label': '🔮 Forecast',
            'content': lambda: render_forecast_tab(filtered_df)
        },
        {
            'label': '💡 Insights',
            'content': lambda: render_insights_tab(filtered_df, anomaly_df, kpi_data)
        }
    ]

    render_tabs(tab_configs)


def render_overview_tab(df: pd.DataFrame, analyzer: CostAnalyzer, anomaly_df: pd.DataFrame):
    """Render overview dashboard."""
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Daily Spending Trend")
        daily = analyzer.daily_trend()
        daily['anomaly'] = anomaly_df.set_index('date').loc[daily['date'], 'is_anomaly'].values if 'is_anomaly' in anomaly_df.columns else False
        fig = create_spending_trend_chart(daily)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Monthly Comparison")
        monthly = analyzer.monthly_breakdown()
        fig = create_monthly_comparison_chart(monthly)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top 5 Services by Cost")
    top_services = analyzer.service_breakdown(top_n=5)
    fig = create_service_breakdown_chart(top_services, top_n=5)
    st.plotly_chart(fig, use_container_width=True)

    # Download button
    create_download_button(df, "finopsflow_overview.csv")


def render_trends_tab(df: pd.DataFrame, analyzer: CostAnalyzer):
    """Render spending trends."""
    st.subheader("Daily Spending Trend")
    daily = analyzer.daily_trend()
    fig = create_spending_trend_chart(daily)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Monthly Spending")
    monthly = analyzer.monthly_breakdown()
    fig = create_monthly_comparison_chart(monthly)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Daily Cost Breakdown by Service")
    daily_by_service = analyzer.daily_trend(group_by='service')

    # Stacked area chart
    fig = px.area(
        daily_by_service,
        x='date',
        y='cost',
        color='service',
        title='Daily Cost by Service'
    )
    fig.update_layout(template='plotly_white', height=500)
    st.plotly_chart(fig, use_container_width=True)

    create_download_button(daily, "finopsflow_daily_trends.csv")


def render_provider_tab(df: pd.DataFrame, analyzer: CostAnalyzer):
    """Render provider comparison."""
    st.subheader("Cloud Provider Cost Comparison")
    provider_df = analyzer.provider_comparison()

    if not provider_df.empty:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig = create_provider_comparison_chart(provider_df)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            render_provider_comparison(provider_df)
    else:
        render_empty_state("Provider data not available.")

    # Provider trend
    st.subheader("Provider Daily Trend")
    daily_by_provider = analyzer.daily_trend(group_by='provider')

    fig = px.line(
        daily_by_provider,
        x='date',
        y='cost',
        color='provider',
        title='Daily Cost by Provider',
        markers=True
    )
    fig.update_layout(template='plotly_white', height=400)
    st.plotly_chart(fig, use_container_width=True)

    create_download_button(provider_df, "finopsflow_provider_comparison.csv")


def render_service_tab(df: pd.DataFrame, analyzer: CostAnalyzer):
    """Render service breakdown."""
    st.subheader("Service Cost Breakdown")
    service_df = analyzer.service_breakdown(top_n=15)

    col1, col2 = st.columns([2, 1])

    with col1:
        fig = create_service_breakdown_chart(service_df, top_n=15)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        render_service_breakdown_table(service_df)

    # Service trend
    st.subheader("Service Cost Trends")
    daily_by_service = analyzer.daily_trend(group_by='service')

    # Select top 5 services for cleaner chart
    top_5 = service_df.head(5)['service'].tolist()
    trend_top = daily_by_service[daily_by_service['service'].isin(top_5)]

    fig = px.line(
        trend_top,
        x='date',
        y='cost',
        color='service',
        title='Top 5 Services - Daily Cost Trend',
        markers=True
    )
    fig.update_layout(template='plotly_white', height=400)
    st.plotly_chart(fig, use_container_width=True)

    create_download_button(service_df, "finopsflow_service_breakdown.csv")


def render_anomalies_tab(anomaly_df: pd.DataFrame, anomaly_report: Dict):
    """Render anomaly detection results."""
    st.subheader("Anomaly Detection Summary")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Anomalies", anomaly_report.get('total_anomalies', 0))

    with col2:
        by_severity = anomaly_report.get('by_severity', {})
        st.metric("Critical", by_severity.get('critical', 0))

    with col3:
        st.metric("High", by_severity.get('high', 0))

    with col4:
        st.metric("Medium/Low", by_severity.get('medium', 0) + by_severity.get('low', 0))

    st.markdown("---")

    # Anomaly timeline
    st.subheader("Anomaly Timeline")
    fig = create_anomaly_timeline(anomaly_df)
    st.plotly_chart(fig, use_container_width=True)

    # Anomaly table
    st.subheader("Detected Anomalies")
    render_anomaly_table(anomaly_df)

    create_download_button(anomaly_df, "finopsflow_anomalies.csv")


def render_forecast_tab(df: pd.DataFrame):
    """Render spending forecast."""
    st.subheader("Spending Forecast (30 Days)")

    daily = df.groupby('date')['cost'].sum().reset_index()

    forecast_result = calculate_forecast(daily, period=30, method='seasonal')

    col1, col2 = st.columns([3, 1])

    with col1:
        fig = create_forecast_chart(daily, forecast_result['forecasts'])
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.metric("Forecast Method", forecast_result['method'].replace('_', ' ').title())
        st.metric("Avg Daily Cost", f"${forecast_result['average_daily']:,.2f}")
        st.metric("30-Day Forecast", f"${forecast_result['total_forecast']:,.2f}")

    # Forecast table
    st.subheader("Forecast Details")
    forecast_df = pd.DataFrame(forecast_result['forecasts'])
    forecast_df['forecasted_cost'] = forecast_df['forecasted_cost'].apply(lambda x: f'${x:,.2f}')
    st.dataframe(forecast_df, use_container_width=True, hide_index=True)


def render_insights_tab(df: pd.DataFrame, anomaly_df: pd.DataFrame, kpi_data: Dict):
    """Render insights and recommendations."""
    st.subheader("AI-Generated Insights")

    insights = generate_insights(df, anomaly_df, kpi_data)
    render_insights_section(insights)

    st.markdown("---")

    # Cost optimization suggestions
    st.subheader("🎯 Cost Optimization Recommendations")

    recommendations = [
        "Review Reserved Instances / Savings Plans for steady workloads",
        "Identify and terminate idle resources (e.g., unattached volumes, stopped instances)",
        "Implement auto-scaling for variable workloads",
        "Consider Spot Instances for fault-tolerant batch workloads",
        "Enable S3 Intelligent-Tiering for unpredictable access patterns",
        "Review data transfer costs - consider CloudFront/CDN optimization",
        "Set up budget alerts in AWS Budgets / Azure Cost Management",
        "Implement tagging strategy for better cost allocation"
    ]

    for i, rec in enumerate(recommendations, 1):
        st.markdown(f"**{i}.** {rec}")

    st.markdown("---")

    # Unit economics
    st.subheader("📊 Unit Economics")

    if 'user_id' in df.columns:
        user_costs = df.groupby('user_id')['cost'].sum().reset_index()
        user_costs.columns = ['User', 'Total Cost']
        user_costs['Cost per User'] = user_costs['Total Cost']
        st.dataframe(user_costs.head(10), use_container_width=True, hide_index=True)

    if 'api_calls' in df.columns:
        total_calls = df['api_calls'].sum()
        total_cost = df['cost'].sum()
        if total_calls > 0:
            st.metric("Cost per API Call", f"${total_cost / total_calls:.6f}")


if __name__ == "__main__":
    main()