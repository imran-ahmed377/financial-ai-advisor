"""
Plotly visualization functions for financial data.

Provides interactive charts for:
- Spending by category
- Cash flow predictions
- Spending anomalies
- Monthly trends
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


def plot_spending_by_category(transactions: List[Dict], top_n: int = 10) -> Optional[go.Figure]:
    """
    Create interactive bar chart of spending by category over time.
    
    Args:
        transactions: List of transaction dictionaries
        top_n: Show top N categories
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        df['date'] = pd.to_datetime(df['date'])
        
        # Filter expenses only
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return None
        
        # Group by category and month
        expenses['month'] = expenses['date'].dt.to_period('M').astype(str)
        
        # Get top categories
        top_categories = expenses['category'].value_counts().head(top_n).index.tolist()
        expenses = expenses[expenses['category'].isin(top_categories)]
        
        # Aggregate by month and category
        monthly_spending = expenses.groupby(['month', 'category'])['amount'].sum().reset_index()
        
        # Create stacked bar chart
        fig = px.bar(
            monthly_spending,
            x='month',
            y='amount',
            color='category',
            title='Monthly Spending by Category',
            labels={'amount': 'Amount ($)', 'month': 'Month'},
            barmode='stack',
            template='plotly_white',
            hover_data={'amount': ':.2f'}
        )
        
        fig.update_layout(
            hovermode='x unified',
            height=400,
            xaxis_title='Month',
            yaxis_title='Amount ($)',
            legend_title='Category'
        )
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating spending chart: {str(e)}")
        return None


def plot_cash_flow_prediction(
    transactions: List[Dict],
    predictions: Optional[Dict] = None
) -> Optional[go.Figure]:
    """
    Create line chart showing historical cash flow vs predictions.
    
    Args:
        transactions: List of transaction dictionaries
        predictions: Prediction data (optional)
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        df['date'] = pd.to_datetime(df['date'])
        
        # Calculate daily cash flow
        income = df[df['transaction_type'].isin(['income', 'salary'])].copy()
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        # Resample to daily
        daily_income = income.set_index('date')['amount'].resample('D').sum().fillna(0)
        daily_expenses = expenses.set_index('date')['amount'].resample('D').sum().fillna(0)
        daily_net = daily_income - daily_expenses
        
        # Calculate cumulative balance
        cumulative_balance = daily_net.cumsum()
        
        # Create figure with secondary y-axis
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Add cumulative balance line
        fig.add_trace(
            go.Scatter(
                x=cumulative_balance.index,
                y=cumulative_balance.values,
                name='Cumulative Balance',
                line=dict(color='#1f77b4', width=2),
                hovertemplate='<b>Date:</b> %{x|%Y-%m-%d}<br><b>Balance:</b> $%{y:.2f}<extra></extra>'
            ),
            secondary_y=False
        )
        
        # Add prediction range if provided
        if predictions:
            predicted_balance = predictions.get('predicted_30_day_balance', 0)
            confidence_upper = predictions.get('confidence_upper', predicted_balance * 1.1)
            confidence_lower = predictions.get('confidence_lower', predicted_balance * 0.9)
            
            # Add shaded confidence region
            fig.add_trace(
                go.Scatter(
                    x=[cumulative_balance.index.max(), cumulative_balance.index.max() + pd.Timedelta(days=30)],
                    y=[cumulative_balance.iloc[-1], predicted_balance],
                    name='Predicted Balance',
                    line=dict(dash='dash', color='#ff7f0e', width=2),
                    hovertemplate='<b>Prediction:</b> $%{y:.2f}<extra></extra>'
                ),
                secondary_y=False
            )
            
            # Confidence bounds
            fig.add_trace(
                go.Scatter(
                    x=[cumulative_balance.index.max() + pd.Timedelta(days=30),
                       cumulative_balance.index.max() + pd.Timedelta(days=30)],
                    y=[confidence_lower, confidence_upper],
                    fill=None,
                    mode='lines',
                    line_color='rgba(0,0,0,0)',
                    showlegend=False,
                    name='Upper Bound'
                ),
                secondary_y=False
            )
            
            fig.add_trace(
                go.Scatter(
                    x=[cumulative_balance.index.max() + pd.Timedelta(days=30),
                       cumulative_balance.index.max() + pd.Timedelta(days=30)],
                    y=[confidence_upper, confidence_lower],
                    fill='tonexty',
                    fillcolor='rgba(255, 127, 14, 0.2)',
                    mode='lines',
                    line_color='rgba(0,0,0,0)',
                    name='Confidence Range',
                    hovertemplate='<extra></extra>'
                ),
                secondary_y=False
            )
        
        fig.update_layout(
            title='Cash Flow History & Prediction',
            xaxis_title='Date',
            yaxis_title='Balance ($)',
            template='plotly_white',
            hovermode='x unified',
            height=400
        )
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating cash flow chart: {str(e)}")
        return None


def plot_spending_anomalies(transactions: List[Dict]) -> Optional[go.Figure]:
    """
    Create scatter plot highlighting unusual transactions.
    
    Args:
        transactions: List of transaction dictionaries
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        df['date'] = pd.to_datetime(df['date'])
        
        # Filter expenses
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return None
        
        # Calculate z-scores by category
        def calculate_zscore(group):
            mean = group['amount'].mean()
            std = group['amount'].std()
            if std == 0:
                group['z_score'] = 0
            else:
                group['z_score'] = abs((group['amount'] - mean) / std)
            return group
        
        expenses = expenses.groupby('category', group_keys=False).apply(calculate_zscore)
        
        # Identify anomalies (z-score > 2)
        expenses['anomaly'] = expenses['z_score'] > 2
        
        # Create scatter plot
        fig = px.scatter(
            expenses,
            x='date',
            y='amount',
            color='category',
            size='z_score',
            hover_data=['description', 'z_score'],
            title='Spending Anomalies by Category',
            labels={'amount': 'Amount ($)', 'date': 'Date'},
            template='plotly_white'
        )
        
        # Highlight anomalies
        anomalies = expenses[expenses['anomaly']]
        if len(anomalies) > 0:
            fig.add_trace(
                go.Scatter(
                    x=anomalies['date'],
                    y=anomalies['amount'],
                    mode='markers',
                    marker=dict(
                        size=12,
                        color='rgba(255, 0, 0, 0)',
                        line=dict(color='red', width=2)
                    ),
                    name='Anomalies',
                    hovertemplate='<b>Amount:</b> $%{y:.2f}<extra></extra>'
                )
            )
        
        fig.update_layout(
            height=400,
            hovermode='closest'
        )
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating anomaly chart: {str(e)}")
        return None


def plot_monthly_trends(transactions: List[Dict]) -> Optional[go.Figure]:
    """
    Create trend line showing spending over months.
    
    Args:
        transactions: List of transaction dictionaries
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.to_period('M').astype(str)
        
        # Filter expenses
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return None
        
        # Group by month
        monthly = expenses.groupby('month')['amount'].agg(['sum', 'count']).reset_index()
        monthly.columns = ['month', 'total_spending', 'transaction_count']
        
        # Create dual-axis chart
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Total spending
        fig.add_trace(
            go.Bar(
                x=monthly['month'],
                y=monthly['total_spending'],
                name='Total Spending',
                marker_color='#1f77b4',
                hovertemplate='<b>Month:</b> %{x}<br><b>Spending:</b> $%{y:.2f}<extra></extra>'
            ),
            secondary_y=False
        )
        
        # Transaction count
        fig.add_trace(
            go.Scatter(
                x=monthly['month'],
                y=monthly['transaction_count'],
                name='Transaction Count',
                line=dict(color='#ff7f0e', width=2),
                marker=dict(size=8),
                hovertemplate='<b>Month:</b> %{x}<br><b>Transactions:</b> %{y}<extra></extra>'
            ),
            secondary_y=True
        )
        
        fig.update_layout(
            title='Monthly Spending Trends',
            xaxis_title='Month',
            yaxis_title='Total Spending ($)',
            yaxis2_title='Transaction Count',
            template='plotly_white',
            hovermode='x unified',
            height=400
        )
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating trend chart: {str(e)}")
        return None


def plot_category_comparison(transactions: List[Dict]) -> Optional[go.Figure]:
    """
    Create pie chart showing spending distribution by category.
    
    Args:
        transactions: List of transaction dictionaries
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        
        # Filter expenses
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return None
        
        # Aggregate by category
        category_totals = expenses.groupby('category')['amount'].sum().sort_values(ascending=False)
        
        # Create pie chart
        fig = px.pie(
            values=category_totals.values,
            names=category_totals.index,
            title='Spending Distribution by Category',
            template='plotly_white',
            hole=0.3  # Donut chart
        )
        
        fig.update_traces(
            hovertemplate='<b>%{label}</b><br>Amount: $%{value:.2f}<br>% of total: %{percent}<extra></extra>'
        )
        
        fig.update_layout(height=400)
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating category comparison chart: {str(e)}")
        return None


def plot_daily_spending_heatmap(transactions: List[Dict]) -> Optional[go.Figure]:
    """
    Create heatmap of daily spending (day of week vs week of month).
    
    Args:
        transactions: List of transaction dictionaries
    
    Returns:
        Plotly Figure or None
    """
    try:
        df = pd.DataFrame(transactions)
        df['date'] = pd.to_datetime(df['date'])
        
        # Filter expenses
        expenses = df[df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return None
        
        # Create day features
        expenses['day_of_week'] = expenses['date'].dt.day_name()
        expenses['week_of_month'] = (expenses['date'].dt.day - 1) // 7 + 1
        
        # Aggregate
        heatmap_data = expenses.groupby(['week_of_month', 'day_of_week'])['amount'].sum().reset_index()
        heatmap_pivot = heatmap_data.pivot(index='day_of_week', columns='week_of_month', values='amount').fillna(0)
        
        # Reorder days
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        heatmap_pivot = heatmap_pivot.reindex([d for d in day_order if d in heatmap_pivot.index])
        
        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=heatmap_pivot.values,
            x=[f'Week {int(w)}' for w in heatmap_pivot.columns],
            y=heatmap_pivot.index,
            colorscale='Blues',
            hovertemplate='<b>%{y}</b><br>Week: %{x}<br>Spending: $%{z:.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title='Daily Spending Heatmap',
            xaxis_title='Week of Month',
            yaxis_title='Day of Week',
            height=300
        )
        
        return fig
    
    except Exception as e:
        logger.error(f"Error creating heatmap: {str(e)}")
        return None
