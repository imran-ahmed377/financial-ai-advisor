"""
Safety guardrails and validation for AI recommendations.

Ensures:
- AI outputs are validated against expected schemas
- Predictions stay within reasonable bounds
- Compliance disclaimers are included
- All decisions are logged for audit trails
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Define reasonable bounds for financial predictions
BOUNDS = {
    "balance_variance": 0.5,  # Allow ±50% variance from calculated prediction
    "investment_percent": 0.3,  # Max 30% of balance can be invested
    "spending_increase": 0.5,  # Flag if predicted increase >50%
    "confidence_levels": ["high", "medium", "low"]
}

DISCLAIMERS = {
    "spending": "This analysis is based on historical spending patterns and may not account for sudden changes in circumstances.",
    "cashflow": "Cash flow predictions use averaging methods and assume consistent income/spending patterns.",
    "investment": "These are suggestions only, not financial advice. Always consult a financial advisor before investing.",
    "general": "This AI-generated analysis is for informational purposes only and should not be considered professional financial advice."
}


def validate_prediction_sanity(
    prediction: Dict[str, Any],
    historical_data: Dict[str, Any],
    prediction_type: str = "cashflow"
) -> tuple[bool, Optional[str]]:
    """
    Validate that predictions are within reasonable bounds.
    
    Args:
        prediction: AI-generated prediction
        historical_data: Historical financial data for comparison
        prediction_type: Type of prediction (cashflow, spending, investment)
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        if prediction_type == "cashflow":
            return _validate_cashflow_prediction(prediction, historical_data)
        elif prediction_type == "spending":
            return _validate_spending_prediction(prediction, historical_data)
        elif prediction_type == "investment":
            return _validate_investment_prediction(prediction, historical_data)
        else:
            return True, None
    
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        return False, f"Validation error: {str(e)}"


def _validate_cashflow_prediction(prediction: Dict, historical_data: Dict) -> tuple[bool, Optional[str]]:
    """Validate cash flow predictions."""
    try:
        # Extract predicted balance
        predicted = prediction.get("predicted_30_day_balance")
        if predicted is None:
            return False, "Missing predicted_30_day_balance"
        
        # Extract historical average monthly net flow
        monthly_data = historical_data.get("cash_flow", {}).get("by_month", {})
        if not monthly_data:
            return True, None  # Can't validate without history
        
        # Calculate expected range
        monthly_nets = [m.get("net", 0) for m in monthly_data.values()]
        if not monthly_nets:
            return True, None
        
        avg_monthly_net = sum(monthly_nets) / len(monthly_nets)
        expected_30day = historical_data.get("cash_flow", {}).get("average_monthly_expenses", 0) * -1
        
        # Check if prediction is within reasonable bounds
        max_variance = abs(expected_30day) * BOUNDS["balance_variance"]
        
        if abs(predicted - expected_30day) > max_variance:
            logger.warning(
                f"Prediction variance too high: expected ~{expected_30day:.2f}, got {predicted:.2f}"
            )
            return False, f"Prediction variance exceeds {BOUNDS['balance_variance']*100}% threshold"
        
        # Check confidence level
        confidence = prediction.get("confidence_level", "").lower()
        if confidence not in BOUNDS["confidence_levels"]:
            return False, f"Invalid confidence level: {confidence}"
        
        return True, None
    
    except Exception as e:
        logger.error(f"Cash flow validation error: {str(e)}")
        return False, str(e)


def _validate_spending_prediction(prediction: Dict, historical_data: Dict) -> tuple[bool, Optional[str]]:
    """Validate spending predictions."""
    try:
        current_spending = historical_data.get("spending_by_category", {}).get("total_spending", 0)
        
        # Check each category prediction
        predicted_spending = prediction.get("total_predicted_spending", 0)
        
        # Flag extreme increases
        if predicted_spending > current_spending * (1 + BOUNDS["spending_increase"]):
            logger.warning(f"Spending increase >50%: {current_spending} -> {predicted_spending}")
            return False, "Predicted spending increase exceeds 50% threshold"
        
        return True, None
    
    except Exception as e:
        logger.error(f"Spending validation error: {str(e)}")
        return False, str(e)


def _validate_investment_prediction(prediction: Dict, historical_data: Dict) -> tuple[bool, Optional[str]]:
    """Validate investment recommendations."""
    try:
        total_allocation = prediction.get("total_suggested_allocation", 0)
        
        # Safely extract balance
        estimated_balance = historical_data.get("cash_flow", {}).get("average_monthly_expenses", 5000)
        max_investment = estimated_balance * BOUNDS["investment_percent"]
        
        if total_allocation > max_investment:
            logger.warning(f"Investment allocation too high: ${total_allocation} > ${max_investment}")
            return False, f"Investment allocation exceeds {BOUNDS['investment_percent']*100}% of balance"
        
        return True, None
    
    except Exception as e:
        logger.error(f"Investment validation error: {str(e)}")
        return False, str(e)


def add_compliance_disclaimer(
    recommendation: Dict[str, Any],
    recommendation_type: str = "general"
) -> Dict[str, Any]:
    """
    Add required disclaimers to all recommendations.
    
    Args:
        recommendation: Recommendation dictionary
        recommendation_type: Type of recommendation
    
    Returns:
        Updated recommendation with disclaimers included
    """
    if "disclaimer" not in recommendation:
        recommendation["disclaimer"] = DISCLAIMERS.get(recommendation_type, DISCLAIMERS["general"])
    
    # Add timestamp
    recommendation["generated_at"] = datetime.now().isoformat()
    recommendation["is_ai_generated"] = True
    
    # Add legal notice
    recommendation["legal_notice"] = (
        "This is analysis provided by an AI system for informational purposes only. "
        "It does not constitute financial, legal, or investment advice. "
        "Always consult qualified professionals before making financial decisions."
    )
    
    return recommendation


def log_ai_decision(recommendation: Dict[str, Any], reasoning: str, user_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Log all AI outputs for audit trail.
    
    Args:
        recommendation: The AI recommendation
        reasoning: AI's reasoning for the recommendation
        user_id: User ID if available
    
    Returns:
        Logged decision with metadata
    """
    logged_decision = {
        "timestamp": datetime.now().isoformat(),
        "user_id": user_id,
        "recommendation": recommendation,
        "reasoning": reasoning,
        "validation_status": "pending",
        "approval_status": "pending"
    }
    
    # Log to application logger
    logger.info(
        f"AI Decision logged: "
        f"user_id={user_id}, "
        f"type={recommendation.get('type', 'unknown')}, "
        f"timestamp={logged_decision['timestamp']}"
    )
    
    return logged_decision


def validate_ai_response(response: Dict[str, Any], schema_type: str) -> tuple[bool, Optional[str]]:
    """
    Validate AI response matches expected schema.
    
    Args:
        response: AI response to validate
        schema_type: Expected schema type
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = {
        "spending_analysis": ["key_findings", "top_categories", "summary"],
        "cashflow_prediction": ["predicted_30_day_balance", "confidence_level"],
        "investment": ["recommendations", "total_suggested_allocation", "disclaimer"]
    }
    
    fields = required_fields.get(schema_type, [])
    
    for field in fields:
        if field not in response:
            return False, f"Missing required field: {field}"
    
    return True, None


def sanitize_ai_output(output: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize AI output to remove potentially problematic content.
    
    Args:
        output: Raw AI output
    
    Returns:
        Sanitized output
    """
    sanitized = output.copy()
    
    # Remove any potential sensitive data patterns
    dangerous_patterns = [
        "account number",
        "ssn",
        "credit card",
        "password",
        "api key"
    ]
    
    # Check string fields
    for key, value in sanitized.items():
        if isinstance(value, str):
            value_lower = value.lower()
            for pattern in dangerous_patterns:
                if pattern in value_lower:
                    logger.warning(f"Potentially sensitive data detected in field: {key}")
                    sanitized[key] = "[REDACTED - Sensitive Data]"
    
    return sanitized


def create_audit_log_entry(
    decision_id: str,
    user_id: int,
    action: str,
    details: Dict[str, Any],
    timestamp: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Create an audit log entry for compliance.
    
    Args:
        decision_id: Unique ID for this decision
        user_id: User ID
        action: What action was taken (suggested, approved, rejected)
        details: Details of the action
        timestamp: When it happened
    
    Returns:
        Audit log entry
    """
    return {
        "decision_id": decision_id,
        "user_id": user_id,
        "action": action,
        "timestamp": timestamp or datetime.now().isoformat(),
        "details": details,
        "logged_by": "system"
    }


def generate_compliance_report(audit_logs: list) -> Dict[str, Any]:
    """
    Generate compliance report from audit logs.
    
    Args:
        audit_logs: List of audit log entries
    
    Returns:
        Compliance report summary
    """
    total_decisions = len(audit_logs)
    approved = len([log for log in audit_logs if log.get("action") == "approved"])
    rejected = len([log for log in audit_logs if log.get("action") == "rejected"])
    
    return {
        "report_date": datetime.now().isoformat(),
        "total_decisions": total_decisions,
        "approved": approved,
        "rejected": rejected,
        "approval_rate": f"{(approved / max(1, total_decisions)) * 100:.1f}%",
        "audit_logs": audit_logs
    }
