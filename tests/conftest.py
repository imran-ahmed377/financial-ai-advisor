"""
Pytest configuration and shared fixtures.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@pytest.fixture
def sample_transaction_data():
    """Fixture providing sample transaction data."""
    return [
        {
            "date": "2026-01-01",
            "category": "groceries",
            "amount": 50.0,
            "description": "Weekly groceries",
            "transaction_type": "expense"
        },
        {
            "date": "2026-01-02",
            "category": "salary",
            "amount": 3000.0,
            "description": "Monthly salary",
            "transaction_type": "income"
        },
        {
            "date": "2026-01-03",
            "category": "rent",
            "amount": 1200.0,
            "description": "Monthly rent",
            "transaction_type": "expense"
        }
    ]


@pytest.fixture
def financial_metrics_data(sample_transaction_data):
    """Fixture providing FinancialMetrics instance."""
    from financial_metrics import FinancialMetrics
    return FinancialMetrics(sample_transaction_data)
