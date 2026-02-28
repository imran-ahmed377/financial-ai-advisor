"""
Unit tests for ai_safety module.
"""

import pytest
from src.ai_safety import (
    validate_prediction_sanity,
    add_compliance_disclaimer,
    validate_ai_response
)


class TestPredictionValidation:
    """Test prediction validation."""
    
    @pytest.fixture
    def historical_data(self):
        """Create sample historical data."""
        return {
            "cash_flow": {
                "average_monthly_expenses": 2000.0,
                "by_month": {
                    "2026-01": {"net": 500.0},
                    "2026-02": {"net": 600.0}
                }
            },
            "spending_by_category": {
                "total_spending": 2000.0
            }
        }
    
    def test_valid_cashflow_prediction(self, historical_data):
        """Test that valid predictions pass validation."""
        prediction = {
            "predicted_30_day_balance": 5100.0,
            "confidence_level": "high"
        }
        
        is_valid, error = validate_prediction_sanity(
            prediction,
            historical_data,
            prediction_type="cashflow"
        )
        
        # Should pass because prediction is reasonable
        assert is_valid or error is None
    
    def test_invalid_confidence_level(self, historical_data):
        """Test that invalid confidence levels fail validation."""
        prediction = {
            "predicted_30_day_balance": 5000.0,
            "confidence_level": "super_high"  # Invalid
        }
        
        is_valid, error = validate_prediction_sanity(
            prediction,
            historical_data,
            prediction_type="cashflow"
        )
        
        assert is_valid == False


class TestComplianceDisclaimer:
    """Test compliance disclaimer addition."""
    
    def test_add_spending_disclaimer(self):
        """Test adding spending disclaimer."""
        rec = {"type": "spending"}
        updated = add_compliance_disclaimer(rec, recommendation_type="spending")
        
        assert "disclaimer" in updated
        assert "generated_at" in updated
        assert updated["is_ai_generated"] == True
        assert "legal_notice" in updated
    
    def test_add_investment_disclaimer(self):
        """Test adding investment disclaimer."""
        rec = {"type": "investment"}
        updated = add_compliance_disclaimer(rec, recommendation_type="investment")
        
        assert "disclaimer" in updated
        assert "These are suggestions only" in updated["disclaimer"]


class TestResponseValidation:
    """Test response schema validation."""
    
    def test_valid_spending_analysis(self):
        """Test valid spending analysis response."""
        response = {
            "key_findings": ["High spending"],
            "top_categories": ["Food"],
            "summary": "Spending is normal"
        }
        
        is_valid, error = validate_ai_response(response, "spending_analysis")
        assert is_valid == True
    
    def test_missing_required_field(self):
        """Test that missing fields fail validation."""
        response = {
            "key_findings": ["High spending"],
            # Missing "top_categories" and "summary"
        }
        
        is_valid, error = validate_ai_response(response, "spending_analysis")
        assert is_valid == False
        assert "Missing required field" in error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
