"""
Unit tests for financial_metrics module.
"""

import pytest
from src.financial_metrics import FinancialMetrics


class TestFinancialMetrics:
    """Test FinancialMetrics class."""
    
    @pytest.fixture
    def sample_transactions(self):
        """Create sample transactions for testing."""
        return [
            {
                "date": "2026-01-01",
                "category": "groceries",
                "amount": 50.0,
                "description": "Groceries",
                "transaction_type": "expense"
            },
            {
                "date": "2026-01-02",
                "category": "groceries",
                "amount": 55.0,
                "description": "Groceries",
                "transaction_type": "expense"
            },
            {
                "date": "2026-01-03",
                "category": "rent",
                "amount": 1200.0,
                "description": "Rent",
                "transaction_type": "expense"
            },
            {
                "date": "2026-01-04",
                "category": "salary",
                "amount": 3000.0,
                "description": "Salary",
                "transaction_type": "income"
            },
            {
                "date": "2026-01-05",
                "category": "groceries",
                "amount": 500.0,  # Anomaly
                "description": "Big purchase",
                "transaction_type": "expense"
            }
        ]
    
    def test_initialization(self, sample_transactions):
        """Test FinancialMetrics initialization."""
        metrics = FinancialMetrics(sample_transactions)
        assert len(metrics.df) == 5
    
    def test_spending_by_category(self, sample_transactions):
        """Test spending calculation by category."""
        metrics = FinancialMetrics(sample_transactions)
        spending = metrics.calculate_spending_by_category()
        
        assert spending["total_spending"] > 0
        assert "groceries" in spending["by_category"]
        assert spending["by_category"]["groceries"]["count"] == 3
    
    def test_anomaly_detection(self, sample_transactions):
        """Test anomaly detection."""
        metrics = FinancialMetrics(sample_transactions)
        anomalies = metrics.detect_spending_anomalies()
        
        # Should detect the $500 grocery purchase as anomalous
        assert len(anomalies) > 0
        assert any(a["amount"] == 500.0 for a in anomalies)
    
    def test_cash_flow(self, sample_transactions):
        """Test cash flow calculation."""
        metrics = FinancialMetrics(sample_transactions)
        cashflow = metrics.calculate_cash_flow()
        
        assert cashflow["total_income"] == 3000.0
        assert cashflow["total_expenses"] > 0
        assert "by_month" in cashflow
    
    def test_trends(self, sample_transactions):
        """Test trend analysis."""
        metrics = FinancialMetrics(sample_transactions)
        trends = metrics.analyze_trends(days_back=30)
        
        assert "overall_trend" in trends
        assert "weekly_spending" in trends
        assert "date_range" in trends
    
    def test_month_end_prediction(self, sample_transactions):
        """Test month-end balance prediction."""
        metrics = FinancialMetrics(sample_transactions)
        prediction = metrics.predict_month_end_balance(current_balance=5000.0)
        
        assert "projected_balance" in prediction
        assert "confidence_interval" in prediction
        assert prediction["current_balance"] == 5000.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
