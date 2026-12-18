"""Cost Analysis Module for FinOpsFlow.

Provides cost calculations and analytics for cloud spending.
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class CostAnalyzer:
    """Analyze cloud cost data and compute metrics."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self._validate_schema()

    def _validate_schema(self):
        """Validate expected columns exist."""
        required_cols = ['date', 'cost', 'service']
        missing = [col for col in required_cols if col not in self.df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")

    def total_spending(self, period: Optional[Tuple[str, str]] = None) -> float:
        """Get total spending over optional period.

        Args:
            period: Tuple of (start_date, end_date) in 'YYYY-MM-DD' format

        Returns:
            Total cost amount
        """
        if period:
            start, end = period
            mask = (self.df['date'] >= start) & (self.df['date'] <= end)
            return self.df.loc[mask, 'cost'].sum()
        return self.df['cost'].sum()

    def daily_trend(
        self,
        group_by: Optional[str] = None
    ) -> pd.DataFrame:
        """Get daily spending trends.

        Args:
            group_by: Optional column to group by (e.g., 'service', 'account')

        Returns:
            DataFrame with daily spend totals
        """
        if group_by:
            return (
                self.df
                .groupby(['date', group_by])['cost']
                .sum()
                .reset_index()
            )
        return (
            self.df
            .groupby('date')['cost']
            .sum()
            .reset_index()
        )

    def monthly_breakdown(self) -> pd.DataFrame:
        """Get monthly spending breakdown.

        Returns:
            DataFrame with monthly totals
        """
        df = self.df.copy()
        df['month'] = pd.to_datetime(df['date']).dt.to_period('M')
        return df.groupby('month')['cost'].sum().reset_index()

    def service_breakdown(
        self,
        top_n: int = 10,
        period: Optional[Tuple[str, str]] = None
    ) -> pd.DataFrame:
        """Get cost breakdown by service.

        Args:
            top_n: Number of top services to return
            period: Optional date range

        Returns:
            DataFrame with service costs
        """
        df = self.df
        if period:
            start, end = period
            mask = (df['date'] >= start) & (df['date'] <= end)
            df = df.loc[mask]

        result = (
            df
            .groupby('service')['cost']
            .sum()
            .sort_values(ascending=False)
            .head(top_n)
            .reset_index()
        )
        result['percentage'] = (
            result['cost'] / result['cost'].sum() * 100
        )
        return result

    def account_breakdown(self) -> pd.DataFrame:
        """Get cost breakdown by cloud account.

        Returns:
            DataFrame with account costs
        """
        if 'account_id' not in self.df.columns:
            return pd.DataFrame()

        result = (
            self.df
            .groupby('account_id')['cost']
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        result['percentage'] = result['cost'] / result['cost'].sum() * 100
        return result

    def provider_comparison(self) -> pd.DataFrame:
        """Compare costs between AWS and Azure.

        Returns:
            DataFrame with provider costs
        """
        if 'provider' not in self.df.columns:
            return pd.DataFrame()

        result = (
            self.df
            .groupby('provider')['cost']
            .sum()
            .reset_index()
        )
        result['percentage'] = result['cost'] / result['cost'].sum() * 100
        return result

    def cost_per_user(
        self,
        user_col: str = 'user_id',
        period: Optional[Tuple[str, str]] = None
    ) -> pd.DataFrame:
        """Calculate cost per user.

        Args:
            user_col: Column name containing user identifiers
            period: Optional date range

        Returns:
            DataFrame with user costs
        """
        if user_col not in self.df.columns:
            return pd.DataFrame()

        df = self.df
        if period:
            start, end = period
            mask = (df['date'] >= start) & (df['date'] <= end)
            df = df.loc[mask]

        result = (
            df
            .groupby(user_col)['cost']
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        result.columns = [user_col, 'cost']
        result['cost_per_user'] = result['cost']
        return result

    def cost_per_api_call(
        self,
        call_col: str = 'api_calls',
        period: Optional[Tuple[str, str]] = None
    ) -> pd.DataFrame:
        """Calculate cost per API call.

        Args:
            call_col: Column name containing API call counts
            period: Optional date range

        Returns:
            DataFrame with costs per API call
        """
        if call_col not in self.df.columns:
            return pd.DataFrame()

        df = self.df
        if period:
            start, end = period
            mask = (df['date'] >= start) & (df['date'] <= end)
            df = df.loc[mask]

        df['total_calls'] = df.groupby('date')[call_col].transform('sum')
        df['cost_per_call'] = df['cost'] / df['total_calls'].replace(0, 1)

        result = (
            df
            .groupby('service')
            .agg({'cost': 'sum', 'total_calls': 'sum', 'cost_per_call': 'mean'})
            .reset_index()
        )
        result['cost_per_call'] = result['cost'] / result['total_calls']
        return result

    def get_kpi_summary(self) -> Dict:
        """Get key performance indicators summary.

        Returns:
            Dictionary with KPI metrics
        """
        df = self.df

        return {
            'total_spending': df['cost'].sum(),
            'avg_daily_spend': df.groupby('date')['cost'].sum().mean(),
            'max_daily_spend': df.groupby('date')['cost'].sum().max(),
            'min_daily_spend': df.groupby('date')['cost'].sum().min(),
            'num_services': df['service'].nunique(),
            'spending_std': df.groupby('date')['cost'].sum().std(),
            'trend_direction': self._calculate_trend()
        }

    def _calculate_trend(self) -> str:
        """Calculate spending trend direction."""
        daily = self.df.groupby('date')['cost'].sum().sort_index()

        if len(daily) < 2:
            return 'stable'

        recent = daily.tail(7).mean()
        older = daily.head(-7).mean()

        if older == 0:
            return 'stable'

        change = (recent - older) / older

        if change > 0.1:
            return 'increasing'
        elif change < -0.1:
            return 'decreasing'
        else:
            return 'stable'


def filter_by_period(
    df: pd.DataFrame,
    start_date: str,
    end_date: str,
    date_col: str = 'date'
) -> pd.DataFrame:
    """Filter DataFrame by date period.

    Args:
        df: Input DataFrame
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        date_col: Name of date column

    Returns:
        Filtered DataFrame
    """
    mask = (df[date_col] >= start_date) & (df[date_col] <= end_date)
    return df.loc[mask].copy()


def calculate_forecast(
    daily_df: pd.DataFrame,
    period: int = 30,
    method: str = 'simple'
) -> Dict:
    """Forecast future spending.

    Args:
        daily_df: DataFrame with daily cost data
        period: Number of days to forecast
        method: Forecast method ('simple', 'seasonal')

    Returns:
        Dictionary with forecast results
    """
    daily_df = daily_df.sort_values('date').reset_index(drop=True)

    if method == 'simple':
        avg_daily = daily_df['cost'].mean()
        trend = daily_df['cost'].diff().mean()

        forecasts = []
        last_date = pd.to_datetime(daily_df['date'].iloc[-1])

        for i in range(1, period + 1):
            forecast_date = last_date + timedelta(days=i)
            forecast_value = avg_daily + (trend * i)
            forecasts.append({
                'date': forecast_date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, forecast_value)
            })

        return {
            'method': 'simple_trend',
            'average_daily': avg_daily,
            'trend': trend,
            'forecasts': forecasts,
            'total_forecast': sum(f['forecasted_cost'] for f in forecasts)
        }

    elif method == 'seasonal':
        last_30 = daily_df.tail(30)
        avg_daily = last_30['cost'].mean()

        forecasts = []
        last_date = pd.to_datetime(daily_df['date'].iloc[-1])

        for i in range(1, period + 1):
            forecast_date = last_date + timedelta(days=i)
            day_of_week = forecast_date.dayofweek
            seasonal_factor = 1.0

            dow_avg = last_30.groupby(last_30['date'].dt.dayofweek)['cost'].mean()
            if day_of_week in dow_avg.index:
                seasonal_factor = dow_avg[day_of_week] / avg_daily if avg_daily > 0 else 1.0

            forecast_value = avg_daily * seasonal_factor
            forecasts.append({
                'date': forecast_date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, forecast_value)
            })

        return {
            'method': 'seasonal',
            'average_daily': avg_daily,
            'forecasts': forecasts,
            'total_forecast': sum(f['forecasted_cost'] for f in forecasts)
        }


def summarize_by_dimension(
    df: pd.DataFrame,
    dimension: str,
    cost_col: str = 'cost'
) -> pd.DataFrame:
    """Summarize costs by a given dimension.

    Args:
        df: Input DataFrame
        dimension: Column name to group by
        cost_col: Cost column name

    Returns:
        Summary DataFrame
    """
    result = (
        df
        .groupby(dimension)[cost_col]
        .agg(['sum', 'mean', 'min', 'max', 'count'])
        .reset_index()
    )
    result.columns = [dimension, 'total', 'avg', 'min', 'max', 'count']
    result = result.sort_values('total', ascending=False)
    return result