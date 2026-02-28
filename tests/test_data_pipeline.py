"""
Unit tests for data_pipeline module.
"""

import pytest
from src.data_pipeline import (
    TransactionModel,
    load_csv,
    validate_transactions,
    normalize_data,
    ValidationReport
)
from pydantic import ValidationError


class TestTransactionModel:
    """Test the Pydantic TransactionModel."""
    
    def test_valid_transaction(self):
        """Test creating a valid transaction."""
        trans = TransactionModel(
            date="2026-02-01",
            category="Groceries",
            amount="45.30",
            description="Test purchase"
        )
        assert trans.date == "2026-02-01"
        assert trans.category == "groceries"
        assert trans.amount == 45.30
    
    def test_invalid_date(self):
        """Test that invalid dates raise errors."""
        with pytest.raises(ValidationError):
            TransactionModel(
                date="invalid-date",
                category="Groceries",
                amount="45.30"
            )
    
    def test_invalid_amount(self):
        """Test that invalid amounts raise errors."""
        with pytest.raises(ValidationError):
            TransactionModel(
                date="2026-02-01",
                category="Groceries",
                amount="not-a-number"
            )
    
    def test_amount_with_currency_symbol(self):
        """Test parsing amounts with currency symbols."""
        trans = TransactionModel(
            date="2026-02-01",
            category="Groceries",
            amount="$45.30"
        )
        assert trans.amount == 45.30
    
    def test_category_normalization(self):
        """Test that categories are normalized to lowercase."""
        trans = TransactionModel(
            date="2026-02-01",
            category="GROCERIES",
            amount="45.30"
        )
        assert trans.category == "groceries"


class TestValidationReport:
    """Test ValidationReport class."""
    
    def test_add_valid_row(self):
        """Test adding valid rows."""
        report = ValidationReport()
        report.add_valid(1, {"category": "groceries", "amount": 45.30})
        assert len(report.valid_rows) == 1
    
    def test_add_invalid_row(self):
        """Test adding invalid rows."""
        report = ValidationReport()
        report.add_invalid(2, {"bad": "data"}, "Invalid format")
        assert len(report.invalid_rows) == 1
        assert len(report.errors) == 1
    
    def test_summary(self):
        """Test generating summary statistics."""
        report = ValidationReport()
        report.add_valid(1, {"category": "groceries"})
        report.add_valid(2, {"category": "rent"})
        report.add_invalid(3, {"bad": "data"}, "Error")
        
        summary = report.summary()
        assert summary["total_rows"] == 3
        assert summary["valid_rows"] == 2
        assert summary["invalid_rows"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
