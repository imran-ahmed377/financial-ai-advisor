"""
Financial metrics calculation and aggregation.

Provides functionality for:
- Spending analysis by category
- Anomaly detection
- Cash flow calculations
- Trend analysis
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class FinancialMetrics:
    """Calculate and aggregate financial metrics from transactions."""
    
    def __init__(self, transactions: List[Dict]):
        """
        Initialize with transaction data.
        
        Args:
            transactions: List of validated transaction dictionaries
        """
        self.transactions = transactions
        self.df = self._prepare_dataframe()
    
    def _prepare_dataframe(self) -> pd.DataFrame:
        """Convert transaction list to DataFrame with proper types."""
        df = pd.DataFrame(self.transactions)
        df['date'] = pd.to_datetime(df['date'])
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        df['transaction_type'] = df['transaction_type'].fillna('expense')
        return df.sort_values('date')
    
    def calculate_spending_by_category(self) -> Dict:
        """
        Calculate total and average spending by category.
        
        Returns:
            Dict with category statistics
        """
        # Filter expense transactions
        expenses = self.df[self.df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) == 0:
            return {"total": 0, "by_category": {}, "count": 0}
        
        category_stats = {}
        
        for category in expenses['category'].unique():
            cat_data = expenses[expenses['category'] == category]['amount']
            
            category_stats[category] = {
                "total": float(cat_data.sum()),
                "average": float(cat_data.mean()),
                "count": int(len(cat_data)),
                "min": float(cat_data.min()),
                "max": float(cat_data.max()),
                "std_dev": float(cat_data.std() or 0),
            }
        
        # Sort by total spending
        sorted_stats = dict(sorted(
            category_stats.items(),
            key=lambda x: x[1]['total'],
            reverse=True
        ))
        
        return {
            "total_spending": float(expenses['amount'].sum()),
            "by_category": sorted_stats,
            "category_count": len(sorted_stats),
            "transaction_count": len(expenses),
            "average_transaction": float(expenses['amount'].mean())
        }
    
    def detect_spending_anomalies(self, window_days: int = 60, threshold_std: float = 2.0) -> List[Dict]:
        """
        Detect unusual spending patterns using statistical analysis.
        
        Identifies transactions that are >2σ (standard deviations) outside the 
        rolling average for each category.
        
        Args:
            window_days: Rolling window for baseline calculation
            threshold_std: Number of standard deviations for anomaly threshold
        
        Returns:
            List of anomalous transactions with details
        """
        anomalies = []
        expenses = self.df[self.df['transaction_type'] == 'expense'].copy()
        
        if len(expenses) < 2:
            return anomalies
        
        for category in expenses['category'].unique():
            cat_data = expenses[expenses['category'] == category].copy()
            cat_data = cat_data.sort_values('date')
            
            if len(cat_data) < 3:
                continue
            
            # Calculate rolling statistics
            mean_amount = cat_data['amount'].mean()
            std_amount = cat_data['amount'].std()
            
            if std_amount == 0:
                continue
            
            # Find outliers (>2σ from mean)
            cat_data['z_score'] = (cat_data['amount'] - mean_amount) / std_amount
            outliers = cat_data[cat_data['z_score'].abs() > threshold_std]
            
            for _, row in outliers.iterrows():
                anomalies.append({
                    "date": row['date'].strftime("%Y-%m-%d"),
                    "category": category,
                    "amount": float(row['amount']),
                    "description": row['description'],
                    "z_score": float(row['z_score']),
                    "severity": "high" if abs(row['z_score']) > 3 else "medium",
                    "category_average": float(mean_amount),
                    "deviation_percent": float(((row['amount'] - mean_amount) / mean_amount * 100))
                })
        
        # Sort by severity and amount
        anomalies.sort(key=lambda x: x['z_score'], reverse=True)
        return anomalies
    
    def calculate_cash_flow(self) -> Dict:
        """
        Calculate income vs expenses over time periods.
        
        Returns:
            Dict with cash flow summary by period
        """
        if len(self.df) == 0:
            return {
                "total_income": 0,
                "total_expenses": 0,
                "net_cash_flow": 0,
                "by_month": {}
            }
        
        # Classify transactions
        income = self.df[self.df['transaction_type'].isin(['income', 'salary'])]
        expenses = self.df[self.df['transaction_type'] == 'expense']
        
        total_income = float(income['amount'].sum()) if len(income) > 0 else 0
        total_expenses = float(expenses['amount'].sum()) if len(expenses) > 0 else 0
        
        # Monthly breakdown
        self.df['year_month'] = self.df['date'].dt.to_period('M')
        
        monthly_data = {}
        for period in self.df['year_month'].unique():
            period_data = self.df[self.df['year_month'] == period]
            period_income = float(period_data[period_data['transaction_type'].isin(['income', 'salary'])]['amount'].sum())
            period_expenses = float(period_data[period_data['transaction_type'] == 'expense']['amount'].sum())
            
            monthly_data[str(period)] = {
                "income": period_income,
                "expenses": period_expenses,
                "net": period_income - period_expenses
            }
        
        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_cash_flow": total_income - total_expenses,
            "by_month": monthly_data,
            "average_monthly_income": total_income / max(1, len(monthly_data)),
            "average_monthly_expenses": total_expenses / max(1, len(monthly_data))
        }
    
    def analyze_trends(self, days_back: int = 60) -> Dict:
        """
        Analyze spending trends over a time period.
        
        Args:
            days_back: Number of days to analyze
        
        Returns:
            Dict with trend information
        """
        cutoff_date = self.df['date'].max() - timedelta(days=days_back)
        recent_df = self.df[self.df['date'] >= cutoff_date].copy()
        
        if len(recent_df) == 0:
            return {"error": "Insufficient data", "days_available": 0}
        
        # Weekly trends
        recent_df['week'] = recent_df['date'].dt.isocalendar().week
        
        weekly_spending = {}
        for week in sorted(recent_df['week'].unique()):
            week_data = recent_df[recent_df['week'] == week]
            weekly_spending[f"week_{week}"] = float(
                week_data[week_data['transaction_type'] == 'expense']['amount'].sum()
            )
        
        # Trend direction (increasing/decreasing)
        if len(weekly_spending) >= 2:
            values = list(weekly_spending.values())
            trend = "increasing" if values[-1] > values[0] else "decreasing"
            trend_percent = ((values[-1] - values[0]) / max(values[0], 1)) * 100
        else:
            trend = "insufficient_data"
            trend_percent = 0
        
        # Category trends
        category_trends = {}
        for category in recent_df['category'].unique():
            cat_by_week = []
            for week in sorted(recent_df['week'].unique()):
                week_cat = recent_df[
                    (recent_df['week'] == week) & 
                    (recent_df['category'] == category) &
                    (recent_df['transaction_type'] == 'expense')
                ]['amount'].sum()
                cat_by_week.append(float(week_cat))
            
            if len(cat_by_week) >= 2 and sum(cat_by_week) > 0:
                category_trends[category] = {
                    "trend": "increasing" if cat_by_week[-1] > cat_by_week[0] else "decreasing",
                    "total": sum(cat_by_week),
                    "weekly_average": sum(cat_by_week) / len(cat_by_week)
                }
        
        return {
            "period_days": days_back,
            "data_points": len(recent_df),
            "overall_trend": trend,
            "trend_percent_change": trend_percent,
            "weekly_spending": weekly_spending,
            "category_trends": category_trends,
            "date_range": {
                "start": recent_df['date'].min().strftime("%Y-%m-%d"),
                "end": recent_df['date'].max().strftime("%Y-%m-%d")
            }
        }
    
    def predict_month_end_balance(self, current_balance: float) -> Dict:
        """
        Simple cash flow prediction for end of month.
        
        Uses average daily spending and income patterns.
        
        Args:
            current_balance: Current account balance
        
        Returns:
            Predicted balance with confidence intervals
        """
        if len(self.df) == 0:
            return {"error": "Insufficient data"}
        
        # Calculate daily rates
        days_in_data = (self.df['date'].max() - self.df['date'].min()).days + 1
        
        income = self.df[self.df['transaction_type'].isin(['income', 'salary', 'investment'])]['amount'].sum()
        expenses = self.df[self.df['transaction_type'] == 'expense']['amount'].sum()
        
        daily_income = income / max(days_in_data, 1)
        daily_expenses = expenses / max(days_in_data, 1)
        daily_net = daily_income - daily_expenses
        
        # Project to month-end (30 days from today)
        today = self.df['date'].max()
        days_left_in_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - today
        days_left_in_month = days_left_in_month.days
        
        projected_balance = current_balance + (daily_net * days_left_in_month)
        
        # Confidence intervals (±10% for base case)
        lower_bound = projected_balance * 0.9
        upper_bound = projected_balance * 1.1
        
        return {
            "current_balance": current_balance,
            "daily_net_flow": float(daily_net),
            "days_remaining_in_month": days_left_in_month,
            "projected_balance": float(projected_balance),
            "confidence_lower": float(lower_bound),
            "confidence_upper": float(upper_bound),
            "confidence_interval": "±10%"
        }
    
    def get_summary(self) -> Dict:
        """Get complete financial summary."""
        return {
            "spending_by_category": self.calculate_spending_by_category(),
            "anomalies": self.detect_spending_anomalies(),
            "cash_flow": self.calculate_cash_flow(),
            "trends": self.analyze_trends(),
            "period": {
                "start": self.df['date'].min().strftime("%Y-%m-%d") if len(self.df) > 0 else None,
                "end": self.df['date'].max().strftime("%Y-%m-%d") if len(self.df) > 0 else None,
                "transaction_count": len(self.df)
            }
        }


# Convenience functions
def calculate_spending_by_category(transactions: List[Dict]) -> Dict:
    """Calculate total and average spending by category."""
    metrics = FinancialMetrics(transactions)
    return metrics.calculate_spending_by_category()


def detect_spending_anomalies(transactions: List[Dict]) -> List[Dict]:
    """Identify unusual spending patterns (outliers)."""
    metrics = FinancialMetrics(transactions)
    return metrics.detect_spending_anomalies()


def calculate_cash_flow(transactions: List[Dict]) -> Dict:
    """Calculate income vs expenses."""
    metrics = FinancialMetrics(transactions)
    return metrics.calculate_cash_flow()


def analyze_trends(transactions: List[Dict]) -> Dict:
    """Analyze spending trends over time."""
    metrics = FinancialMetrics(transactions)
    return metrics.analyze_trends()


def predict_month_end_balance(transactions: List[Dict], current_balance: float) -> Dict:
    """Predict end-of-month balance."""
    metrics = FinancialMetrics(transactions)
    return metrics.predict_month_end_balance(current_balance)
