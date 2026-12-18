"""Chart components for FinOpsFlow Dashboard.

Reusable Plotly chart functions for the dashboard.
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


def create_spending_trend_chart(
    daily_df: pd.DataFrame,
    title: str = "Daily Spending Trend",
    currency: str = "$"
) -> go.Figure:
    """Create a line chart showing daily spending trend.

    Args:
        daily_df: DataFrame with 'date' and 'cost' columns
        title: Chart title
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    df = daily_df.sort_values('date').copy()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['cost'],
        mode='lines+markers',
        name='Daily Spend',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=6),
        hovertemplate=f'%{{x|%Y-%m-%d}}<br>{currency}%{{y:,.2f}}<extra></extra>'
    ))

    if 'anomaly' in df.columns and df['anomaly'].any():
        anomaly_df = df[df['anomaly'] == True]
        fig.add_trace(go.Scatter(
            x=anomaly_df['date'],
            y=anomaly_df['cost'],
            mode='markers',
            name='Anomaly',
            marker=dict(color='red', size=12, symbol='x'),
            showlegend=True
        ))

    fig.update_layout(
        title=title,
        xaxis_title='Date',
        yaxis_title=f'Cost ({currency})',
        hovermode='x unified',
        template='plotly_white',
        height=400,
        margin=dict(l=20, r=20, t=40, b=20)
    )

    fig.update_xaxes(tickformat='%Y-%m-%d', tickangle=-45)
    fig.update_yaxes(tickprefix=currency, hoverformat=',.2f')

    return fig


def create_monthly_comparison_chart(
    monthly_df: pd.DataFrame,
    title: str = "Monthly Spending Comparison",
    currency: str = "$"
) -> go.Figure:
    """Create a bar chart for monthly spending.

    Args:
        monthly_df: DataFrame with 'month' and 'cost' columns
        title: Chart title
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    df = monthly_df.copy()
    df['month_str'] = df['month'].astype(str)

    colors = px.colors.qualitative.Set1[:10]

    fig = go.Figure(go.Bar(
        x=df['month_str'],
        y=df['cost'],
        marker_color=colors[0],
        text=df['cost'].apply(lambda x: f'{currency}{x:,.0f}'),
        textposition='auto',
        hovertemplate=f'%{{x}}<br>{currency}%{{y:,.2f}}<extra></extra>'
    ))

    fig.update_layout(
        title=title,
        xaxis_title='Month',
        yaxis_title=f'Cost ({currency})',
        template='plotly_white',
        height=400,
        margin=dict(l=20, r=20, t=40, b=20)
    )

    fig.update_yaxes(tickprefix=currency, hoverformat=',.2f')

    return fig


def create_service_breakdown_chart(
    service_df: pd.DataFrame,
    title: str = "Top Services by Cost",
    currency: str = "$",
    top_n: int = 10
) -> go.Figure:
    """Create a horizontal bar chart for service cost breakdown.

    Args:
        service_df: DataFrame with 'service' and 'cost' columns
        title: Chart title
        currency: Currency symbol
        top_n: Number of services to show

    Returns:
        Plotly Figure object
    """
    df = service_df.head(top_n).sort_values('cost', ascending=True)

    fig = go.Figure(go.Bar(
        y=df['service'],
        x=df['cost'],
        orientation='h',
        marker_color='steelblue',
        text=df['cost'].apply(lambda x: f'{currency}{x:,.0f}'),
        textposition='outside',
        hovertemplate='%{y}<br>' + f'{currency}' + '%{{x:,.2f}}<extra></extra>'
    ))

    fig.update_layout(
        title=title,
        xaxis_title=f'Cost ({currency})',
        yaxis_title='Service',
        template='plotly_white',
        height=max(400, len(df) * 30),
        margin=dict(l=100, r=20, t=40, b=20)
    )

    fig.update_xaxes(tickprefix=currency, automargin=True)
    fig.update_yaxes(autorange='reversed')

    return fig


def create_provider_comparison_chart(
    provider_df: pd.DataFrame,
    title: str = "Cloud Provider Cost Comparison",
    currency: str = "$"
) -> go.Figure:
    """Create a pie chart for provider cost comparison.

    Args:
        provider_df: DataFrame with 'provider' and 'cost' columns
        title: Chart title
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    colors = ['#4169E1', '#2083E5', '#78B5C7', '#7570e4', '#ff7f0e']

    fig = go.Figure(go.Pie(
        labels=provider_df['provider'],
        values=provider_df['cost'],
        marker_colors=colors[:len(provider_df)],
        text=provider_df['provider'],
        textinfo='label+percent',
        hovertemplate='%{label}<br>' + f'{currency}' + '%{{value:,.2f}}<br>' +
                      'Percent: %{percent}<extra></extra>'
    ))

    fig.update_layout(
        title=title,
        template='plotly_white',
        height=500,
    )

    return fig


def create_kpi_cards(kpi_data: Dict, currency: str = "$") -> Dict:
    """Generate card data for KPI displays.

    Args:
        kpi_data: Dictionary with KPI metrics
        currency: Currency symbol

    Returns:
        Dictionary with formatted card data
    """
    cards = {
        'total_spending': {
            'title': 'Total Spending',
            'value': f'{currency}{kpi_data.get("total_spending", 0):,.2f}',
            'change': _format_change(kpi_data, 'total_spending'),
            'icon': '💰'
        },
        'avg_daily': {
            'title': 'Avg Daily Spend',
            'value': f'{currency}{kpi_data.get("avg_daily_spend", 0):,.2f}',
            'change': _format_change(kpi_data, 'avg_daily_spend'),
            'icon': '📊'
        },
        'services': {
            'title': 'Active Services',
            'value': f'{kpi_data.get("num_services", 0):,}',
            'change': None,
            'icon': '⚙️'
        },
        'trend': {
            'title': 'Spending Trend',
            'value': kpi_data.get("trend_direction", "stable").capitalize(),
            'change': None,
            'icon': '📈'
        }
    }

    return cards


def _format_change(kpi_data: Dict, metric: str) -> Optional[str]:
    """Format change indicator for a metric."""
    trend = kpi_data.get('trend_direction', 'stable')
    if trend == 'increasing':
        return '🔺'
    elif trend == 'decreasing':
        return '🔻'
    return '-'


def create_cost_distribution_chart(
    df: pd.DataFrame,
    dimension: str = 'service',
    currency: str = "$"
) -> go.Figure:
    """Create a sunburst or pie chart for cost distribution.

    Args:
        df: DataFrame with cost data
        dimension: Dimension to break down by
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    if dimension not in df.columns:
        return go.Figure()

    summary = df.groupby(dimension)['cost'].sum().sort_values(ascending=False)

    fig = go.Figure(go.Pie(
        labels=summary.index,
        values=summary.values,
        textinfo='label+percent',
        hovertemplate='%{label}<br>' + f'{currency}' + '%{{value:,.2f}}<br>' +
                      'Percent: %{percent}<extra></extra>'
    ))

    fig.update_layout(
        title=f'Cost Distribution by {dimension.title()}',
        template='plotly_white',
        height=500
    )

    return fig


def create_anomaly_timeline(
    anomaly_df: pd.DataFrame,
    title: str = "Anomaly Timeline",
    currency: str = "$"
) -> go.Figure:
    """Create a timeline chart showing when anomalies occurred.

    Args:
        anomaly_df: DataFrame with detected anomalies
        title: Chart title
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    if 'is_anomaly' not in anomaly_df.columns:
        anomaly_df = anomaly_df.copy()
        anomaly_df['is_anomaly'] = False

    normal = anomaly_df[anomaly_df['is_anomaly'] == False]
    anomalies = anomaly_df[anomaly_df['is_anomaly'] == True]

    fig = go.Figure()

    if len(normal) > 0:
        fig.add_trace(go.Scatter(
            x=normal['date'],
            y=normal['cost'],
            mode='lines+markers',
            name='Normal',
            line=dict(color='lightgrey', width=1),
            marker=dict(size=4, color='lightgrey'),
            showlegend=True
        ))

    if len(anomalies) > 0:
        fig.add_trace(go.Scatter(
            x=anomalies['date'],
            y=anomalies['cost'],
            mode='markers',
            name='Anomaly',
            marker=dict(color='red', size=12, symbol='x'),
            showlegend=True
        ))

    fig.update_layout(
        title=title,
        xaxis_title='Date',
        yaxis_title=f'Cost ({currency})',
        template='plotly_white',
        height=400,
        margin=dict(l=20, r=20, t=40, b=20),
        hovermode='x unified'
    )

    fig.update_xaxes(tickformat='%Y-%m-%d', tickangle=-45)
    fig.update_yaxes(tickprefix=currency, hoverformat=',.2f')

    return fig


def create_forecast_chart(
    historical_df: pd.DataFrame,
    forecast_df: List[Dict],
    title: str = "Spending Forecast",
    currency: str = "$"
) -> go.Figure:
    """Create a chart showing historical data with forecast.

    Args:
        historical_df: DataFrame with historical daily costs
        forecast_df: List of forecast dictionaries with 'date' and 'forecasted_cost'
        title: Chart title
        currency: Currency symbol

    Returns:
        Plotly Figure object
    """
    fig = go.Figure()

    hist_df = historical_df.sort_values('date').copy()

    fig.add_trace(go.Scatter(
        x=hist_df['date'],
        y=hist_df['cost'],
        mode='lines+markers',
        name='Historical',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=4),
        hovertemplate=f'%{{x|%Y-%m-%d}}<br>{currency}%{{y:,.2f}}<extra></extra>'
    ))

    if forecast_df:
        forecast_dates = [f['date'] for f in forecast_df]
        forecast_values = [f['forecasted_cost'] for f in forecast_df]

        fig.add_trace(go.Scatter(
            x=forecast_dates,
            y=forecast_values,
            mode='lines+markers',
            name='Forecast',
            line=dict(color='#ff7f0e', width=2, dash='dash'),
            marker=dict(size=6),
            hovertemplate=f'%{{x}}<br>{currency}%{{y:,.2f}}<extra></extra>'
        ))

    fig.update_layout(
        title=title,
        xaxis_title='Date',
        yaxis_title=f'Cost ({currency})',
        template='plotly_white',
        height=400,
        margin=dict(l=20, r=20, t=40, b=20),
        hovermode='x unified'
    )

    fig.update_xaxes(tickformat='%Y-%m-%d', tickangle=-45)
    fig.update_yaxes(tickprefix=currency, hoverformat=',.2f')

    return fig