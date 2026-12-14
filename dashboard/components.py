"""Dashboard components for FinOpsFlow.

Reusable Streamlit UI components.
"""

import streamlit as st
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta


def render_kpi_cards(kpi_data: Dict, currency: str = "$") -> None:
    """Render KPI cards in a row.

    Args:
        kpi_data: Dictionary with KPI metrics
        currency: Currency symbol
    """
    cards = {
        'total_spending': {
            'title': 'Total Spending',
            'value': f'{currency}{kpi_data.get("total_spending", 0):,.2f}',
            'delta': None,
            'icon': '💰'
        },
        'avg_daily': {
            'title': 'Avg Daily Spend',
            'value': f'{currency}{kpi_data.get("avg_daily_spend", 0):,.2f}',
            'delta': None,
            'icon': '📊'
        },
        'max_daily': {
            'title': 'Max Daily Spend',
            'value': f'{currency}{kpi_data.get("max_daily_spend", 0):,.2f}',
            'delta': None,
            'icon': '📈'
        },
        'services': {
            'title': 'Active Services',
            'value': f'{kpi_data.get("num_services", 0):,}',
            'delta': None,
            'icon': '⚙️'
        },
        'trend': {
            'title': 'Spending Trend',
            'value': kpi_data.get("trend_direction", "stable").capitalize(),
            'delta': None,
            'icon': '📉'
        }
    }

    cols = st.columns(len(cards))

    for i, (key, card) in enumerate(cards.items()):
        with cols[i]:
            st.metric(
                label=f"{card['icon']} {card['title']}",
                value=card['value'],
                delta=card['delta']
            )


def render_anomaly_card(
    anomaly: Dict,
    currency: str = "$",
    index: int = 0
) -> None:
    """Render a single anomaly alert card.

    Args:
        anomaly: Dictionary with anomaly details
        currency: Currency symbol
        index: Index for unique key
    """
    severity = anomaly.get('severity', 'low')
    severity_colors = {
        'critical': '🔴',
        'high': '🟠',
        'medium': '🟡',
        'low': '🟢'
    }
    severity_icon = severity_colors.get(severity, '⚪')

    with st.expander(f"{severity_icon} {severity.upper()}: {anomaly.get('service', 'Unknown')} - {currency}{anomaly.get('cost', 0):,.2f}", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Date:** {anomaly.get('date', 'N/A')}")
            st.write(f"**Service:** {anomaly.get('service', 'N/A')}")
            st.write(f"**Provider:** {anomaly.get('provider', 'N/A')}")
        with col2:
            st.write(f"**Cost:** {currency}{anomaly.get('cost', 0):,.2f}")
            st.write(f"**Z-Score:** {anomaly.get('z_score', 0):.2f}")
            st.write(f"**Increase:** {anomaly.get('pct_increase', 0) * 100:.1f}%")

        if anomaly.get('description'):
            st.write(f"**Description:** {anomaly['description']}")


def render_anomaly_table(anomaly_df: pd.DataFrame, currency: str = "$") -> None:
    """Render a table of anomalies.

    Args:
        anomaly_df: DataFrame with anomaly data
        currency: Currency symbol
    """
    if anomaly_df.empty:
        st.info("No anomalies detected in the selected period.")
        return

    display_df = anomaly_df.copy()

    if 'is_anomaly' in display_df.columns:
        display_df = display_df[display_df['is_anomaly'] == True]

    if display_df.empty:
        st.info("No anomalies detected in the selected period.")
        return

    cols_to_show = ['date', 'service', 'provider', 'cost', 'z_score', 'pct_increase', 'severity']
    cols_to_show = [c for c in cols_to_show if c in display_df.columns]

    display_df = display_df[cols_to_show].copy()
    display_df['cost'] = display_df['cost'].apply(lambda x: f'{currency}{x:,.2f}')
    display_df['pct_increase'] = display_df['pct_increase'].apply(lambda x: f'{x*100:.1f}%' if pd.notna(x) else 'N/A')
    display_df['z_score'] = display_df['z_score'].apply(lambda x: f'{x:.2f}' if pd.notna(x) else 'N/A')

    display_df.columns = [c.replace('_', ' ').title() for c in display_df.columns]

    st.dataframe(
        display_df.sort_values('Date', ascending=False),
        use_container_width=True,
        hide_index=True
    )


def render_service_breakdown_table(service_df: pd.DataFrame, currency: str = "$") -> None:
    """Render service cost breakdown table.

    Args:
        service_df: DataFrame with service costs
        currency: Currency symbol
    """
    if service_df.empty:
        st.info("No service data available.")
        return

    display_df = service_df.copy()
    display_df['cost'] = display_df['cost'].apply(lambda x: f'{currency}{x:,.2f}')

    if 'percentage' in display_df.columns:
        display_df['percentage'] = display_df['percentage'].apply(lambda x: f'{x:.1f}%')

    display_df.columns = [c.replace('_', ' ').title() for c in display_df.columns]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )


def render_provider_comparison(provider_df: pd.DataFrame, currency: str = "$") -> None:
    """Render provider comparison table.

    Args:
        provider_df: DataFrame with provider costs
        currency: Currency symbol
    """
    if provider_df.empty:
        st.info("No provider data available.")
        return

    display_df = provider_df.copy()
    display_df['cost'] = display_df['cost'].apply(lambda x: f'{currency}{x:,.2f}')

    if 'percentage' in display_df.columns:
        display_df['percentage'] = display_df['percentage'].apply(lambda x: f'{x:.1f}%')

    display_df.columns = [c.replace('_', ' ').title() for c in display_df.columns]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )


def render_date_range_selector(default_days: int = 30) -> tuple:
    """Render date range selector in sidebar.

    Args:
        default_days: Default number of days to look back

    Returns:
        Tuple of (start_date, end_date) as strings
    """
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=default_days)

    col1, col2 = st.columns(2)

    with col1:
        start = st.date_input(
            "Start Date",
            value=start_date,
            max_value=end_date,
            key="start_date"
        )

    with col2:
        end = st.date_input(
            "End Date",
            value=end_date,
            max_value=end_date,
            key="end_date"
        )

    if start > end:
        st.error("Start date must be before end date")
        start, end = end_date - timedelta(days=default_days), end_date

    return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')


def render_provider_filter(df: pd.DataFrame) -> Optional[str]:
    """Render provider filter selector.

    Args:
        df: DataFrame with provider column

    Returns:
        Selected provider or None
    """
    if 'provider' not in df.columns:
        return None

    providers = ['All'] + sorted(df['provider'].unique().tolist())
    selected = st.selectbox("Cloud Provider", providers)

    return None if selected == 'All' else selected


def render_service_filter(df: pd.DataFrame, multi: bool = True) -> List[str]:
    """Render service filter selector.

    Args:
        df: DataFrame with service column
        multi: Whether to allow multiple selection

    Returns:
        List of selected services
    """
    if 'service' not in df.columns:
        return []

    services = sorted(df['service'].unique().tolist())

    if multi:
        selected = st.multiselect("Services", services, default=services[:5] if len(services) > 5 else services)
    else:
        selected = st.selectbox("Service", ['All'] + services)
        selected = [] if selected == 'All' else [selected]

    return selected


def render_anomaly_threshold_slider() -> float:
    """Render anomaly detection threshold slider.

    Returns:
        Selected threshold value
    """
    return st.slider(
        "Anomaly Threshold (Z-Score)",
        min_value=1.0,
        max_value=5.0,
        value=2.0,
        step=0.5,
        help="Higher values = fewer anomalies detected"
    )


def render_refresh_button(label: str = "🔄 Refresh Data") -> bool:
    """Render a refresh button.

    Args:
        label: Button label

    Returns:
        True if button was clicked
    """
    return st.button(label, use_container_width=True)


def render_insights_section(insights: List[str]) -> None:
    """Render insights and recommendations section.

    Args:
        insights: List of insight strings
    """
    st.subheader("💡 Insights & Recommendations")

    for i, insight in enumerate(insights, 1):
        st.markdown(f"**{i}.** {insight}")


def render_data_source_info(source: str = "DuckDB", last_updated: Optional[str] = None) -> None:
    """Render data source information in sidebar.

    Args:
        source: Data source name
        last_updated: Last update timestamp
    """
    st.sidebar.markdown("---")
    st.sidebar.caption(f"**Data Source:** {source}")
    if last_updated:
        st.sidebar.caption(f"**Last Updated:** {last_updated}")


def create_download_button(
    df: pd.DataFrame,
    filename: str = "cost_data.csv",
    label: str = "📥 Download CSV"
) -> None:
    """Create a CSV download button.

    Args:
        df: DataFrame to download
        filename: Output filename
        label: Button label
    """
    csv = df.to_csv(index=False)
    st.download_button(
        label=label,
        data=csv,
        file_name=filename,
        mime='text/csv',
        use_container_width=True
    )


def render_empty_state(message: str = "No data available for the selected filters.") -> None:
    """Render an empty state message.

    Args:
        message: Message to display
    """
    st.info(message)


def render_loading_spinner(message: str = "Loading...") -> Any:
    """Render a loading spinner context manager.

    Args:
        message: Loading message

    Returns:
        Context manager for spinner
    """
    return st.spinner(message)


def render_tabs(tab_configs: List[Dict]) -> None:
    """Render tabs with content.

    Args:
        tab_configs: List of dicts with 'label' and 'content' (callable)
    """
    tab_labels = [t['label'] for t in tab_configs]
    tabs = st.tabs(tab_labels)

    for tab, config in zip(tabs, tab_configs):
        with tab:
            config['content']()