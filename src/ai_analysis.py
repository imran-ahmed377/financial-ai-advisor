"""
LangChain-based AI analysis chains for financial insights.

Orchestrates multi-step analysis workflows:
1. Spending Analysis Chain - Detects trends and anomalies
2. Cash Flow Prediction Chain - Predicts future balance
3. Investment Recommendation Chain - Suggests allocation moves

Uses OpenAI GPT-4 for analysis and GPT-3.5-turbo for summarization to control costs.
"""

import json
import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate, ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.chains import LLMChain, SequentialChain
from langchain.output_parsers import PydanticOutputParser
from langchain.callbacks import get_openai_callback
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ========== Pydantic Models for Output Parsing ==========

class SpendingAnalysis(BaseModel):
    """Structured output for spending analysis."""
    key_findings: List[str] = Field(description="2-3 main spending insights")
    top_categories: List[str] = Field(description="Top 3 spending categories")
    concerns: List[str] = Field(description="Any spending concerns identified")
    positive_notes: List[str] = Field(description="Positive spending habits")
    summary: str = Field(description="One-sentence summary of spending health")


class CashFlowPrediction(BaseModel):
    """Structured output for cash flow prediction."""
    predicted_30_day_balance: float = Field(description="Predicted balance in 30 days")
    predicted_60_day_balance: float = Field(description="Predicted balance in 60 days")
    confidence_level: str = Field(description="Confidence: high, medium, or low")
    risk_factors: List[str] = Field(description="Potential risks to balance")
    opportunities: List[str] = Field(description="Opportunities to improve balance")
    recommendation: str = Field(description="Key recommendation for cash flow management")


class InvestmentRecommendation(BaseModel):
    """Structured output for investment recommendations."""
    recommendations: List[Dict[str, Any]] = Field(description="List of investment suggestions")
    total_suggested_allocation: float = Field(description="Total amount to allocate")
    risk_level: str = Field(description="Overall risk: conservative, moderate, aggressive")
    rationale: str = Field(description="Explanation for the recommendations")
    disclaimer: str = Field(description="Important disclaimer about investment advice")


# ========== Initialize LLMs ==========

def get_llms():
    """Initialize OpenAI LLM instances."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable not set")
    
    # GPT-4 Turbo for main analysis (better reasoning)
    gpt4 = ChatOpenAI(
        model_name="gpt-4-turbo-preview",
        temperature=0.2,  # Low temp for consistent analysis
        openai_api_key=api_key,
        max_tokens=1000
    )
    
    # GPT-3.5 Turbo for summarization (cost-effective)
    gpt35 = ChatOpenAI(
        model_name="gpt-3.5-turbo",
        temperature=0.2,
        openai_api_key=api_key,
        max_tokens=500
    )
    
    return gpt4, gpt35


# ========== Chain 1: Spending Analysis ==========

def create_spending_analysis_chain():
    """Create chain for analyzing spending patterns."""
    gpt4, _ = get_llms()
    
    # Few-shot examples for consistent output format
    system_prompt = """You are an expert financial analyst specializing in personal spending patterns.
Analyze the provided transaction data and identify key spending trends, anomalies, and areas of concern.

Be specific, data-driven, and constructive. Focus on actionable insights.
Always provide output as valid JSON matching the required schema."""
    
    human_prompt = """Analyze this spending data and provide insights:

Spending by Category:
{spending_by_category}

Anomalies Detected:
{anomalies}

Cash Flow:
{cash_flow}

Trends (60-day):
{trends}

Provide your analysis in JSON format with these fields:
- key_findings: array of 2-3 main insights
- top_categories: array of top 3 spending categories  
- concerns: array of spending concerns
- positive_notes: array of positive habits
- summary: one-sentence assessment of spending health"""
    
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(system_prompt),
        HumanMessagePromptTemplate.from_template(human_prompt)
    ])
    
    output_parser = PydanticOutputParser(pydantic_object=SpendingAnalysis)
    
    chain = LLMChain(llm=gpt4, prompt=prompt, output_key="spending_analysis")
    
    return chain, output_parser


# ========== Chain 2: Cash Flow Prediction ==========

def create_cashflow_prediction_chain():
    """Create chain for predicting future cash flow."""
    gpt4, _ = get_llms()
    
    system_prompt = """You are an expert financial forecaster with experience predicting personal cash flow.
Use the provided financial data to project future account balances and identify risks/opportunities.

Be conservative in predictions but realistic. Consider spending patterns, income frequency, and anomalies.
Always provide output as valid JSON matching the required schema."""
    
    human_prompt = """Based on this financial data, predict the cash flow:

Cash Flow History:
{cash_flow}

Spending Analysis:
{spending_analysis}

Trends:
{trends}

Current Balance (estimate): ${current_balance}

Predict the account balance and provide recommendations. Output JSON with:
- predicted_30_day_balance: float
- predicted_60_day_balance: float
- confidence_level: "high", "medium", or "low"
- risk_factors: array of potential risks
- opportunities: array of improvement opportunities
- recommendation: key recommendation"""
    
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(system_prompt),
        HumanMessagePromptTemplate.from_template(human_prompt)
    ])
    
    output_parser = PydanticOutputParser(pydantic_object=CashFlowPrediction)
    
    chain = LLMChain(llm=gpt4, prompt=prompt, output_key="cashflow_prediction")
    
    return chain, output_parser


# ========== Chain 3: Investment Recommendations ==========

def create_investment_recommendation_chain():
    """Create chain for suggesting investment moves."""
    gpt4, _ = get_llms()
    
    system_prompt = """You are an experienced investment advisor focusing on personal wealth building.
Suggest realistic, conservative investment allocation moves based on available funds and spending patterns.

IMPORTANT: These are suggestions only. Final approval must come from the human user.
Always include strong disclaimers that this is not financial advice.
Provide output as valid JSON matching the required schema."""
    
    human_prompt = """Based on this financial profile, suggest investment allocation moves:

Cash Flow Prediction:
{cashflow_prediction}

Available Funds (estimated): ${available_funds}
Risk Tolerance (assumed): moderate

Current Portfolio (if any): {current_portfolio}

Suggest 1-2 realistic investment moves with rationale. Format as JSON:
- recommendations: array of objects with {{name, amount, type, rationale}}
- total_suggested_allocation: float
- risk_level: "conservative", "moderate", or "aggressive"
- rationale: explanation
- disclaimer: Important legal disclaimer"""
    
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(system_prompt),
        HumanMessagePromptTemplate.from_template(human_prompt)
    ])
    
    output_parser = PydanticOutputParser(pydantic_object=InvestmentRecommendation)
    
    chain = LLMChain(llm=gpt4, prompt=prompt, output_key="investment_recommendation")
    
    return chain, output_parser


# ========== Orchestration Function ==========

def run_analysis_workflow(
    financial_metrics: Dict,
    current_balance: float = 5000.0,
    available_funds: float = 1000.0,
    current_portfolio: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run all analysis chains in sequence with context passing.
    
    Args:
        financial_metrics: Output from FinancialMetrics.get_summary()
        current_balance: Current account balance estimate
        available_funds: Available funds for investment
        current_portfolio: Description of current investment portfolio
    
    Returns:
        Dict with all analysis results and recommendations
    """
    try:
        logger.info("Starting financial analysis workflow...")
        
        # Track token usage and costs
        with get_openai_callback() as cb:
            # ===== Chain 1: Spending Analysis =====
            logger.info("Chain 1: Running spending analysis...")
            spending_chain, spending_parser = create_spending_analysis_chain()
            
            spending_input = {
                "spending_by_category": json.dumps(financial_metrics.get("spending_by_category", {}), indent=2),
                "anomalies": json.dumps(financial_metrics.get("anomalies", [])[:5], indent=2),  # Top 5 anomalies
                "cash_flow": json.dumps(financial_metrics.get("cash_flow", {}), indent=2),
                "trends": json.dumps(financial_metrics.get("trends", {}), indent=2)
            }
            
            spending_result = spending_chain.run(**spending_input)
            logger.info(f"Spending analysis result: {spending_result[:200]}...")
            
            # Parse spending analysis
            try:
                spending_analysis = spending_parser.parse(spending_result)
                spending_analysis_dict = spending_analysis.dict()
            except Exception as e:
                logger.warning(f"Spending analysis parsing failed, using raw output: {e}")
                spending_analysis_dict = {"raw_output": spending_result}
            
            # ===== Chain 2: Cash Flow Prediction =====
            logger.info("Chain 2: Running cash flow prediction...")
            cashflow_chain, cashflow_parser = create_cashflow_prediction_chain()
            
            cashflow_input = {
                "cash_flow": json.dumps(financial_metrics.get("cash_flow", {}), indent=2),
                "spending_analysis": json.dumps(spending_analysis_dict, indent=2),
                "trends": json.dumps(financial_metrics.get("trends", {}), indent=2),
                "current_balance": current_balance
            }
            
            cashflow_result = cashflow_chain.run(**cashflow_input)
            logger.info(f"Cash flow prediction result: {cashflow_result[:200]}...")
            
            # Parse cash flow prediction
            try:
                cashflow_prediction = cashflow_parser.parse(cashflow_result)
                cashflow_prediction_dict = cashflow_prediction.dict()
            except Exception as e:
                logger.warning(f"Cash flow prediction parsing failed, using raw output: {e}")
                cashflow_prediction_dict = {"raw_output": cashflow_result}
            
            # ===== Chain 3: Investment Recommendations =====
            logger.info("Chain 3: Running investment recommendations...")
            investment_chain, investment_parser = create_investment_recommendation_chain()
            
            current_portfolio_str = current_portfolio or "No current investments"
            investment_input = {
                "cashflow_prediction": json.dumps(cashflow_prediction_dict, indent=2),
                "available_funds": available_funds,
                "current_portfolio": current_portfolio_str
            }
            
            investment_result = investment_chain.run(**investment_input)
            logger.info(f"Investment recommendation result: {investment_result[:200]}...")
            
            # Parse investment recommendation
            try:
                investment_recommendation = investment_parser.parse(investment_result)
                investment_recommendation_dict = investment_recommendation.dict()
            except Exception as e:
                logger.warning(f"Investment recommendation parsing failed, using raw output: {e}")
                investment_recommendation_dict = {"raw_output": investment_result}
            
            # ===== Token Usage Report =====
            logger.info(f"Token usage: {cb.total_tokens} tokens")
            logger.info(f"Cost: ${cb.total_cost:.4f}")
        
        # ===== Compile Results =====
        results = {
            "timestamp": datetime.now().isoformat(),
            "spending_analysis": spending_analysis_dict,
            "cashflow_prediction": cashflow_prediction_dict,
            "investment_recommendations": investment_recommendation_dict,
            "token_usage": {
                "total_tokens": cb.total_tokens,
                "cost_usd": round(cb.total_cost, 4)
            },
            "workflow_status": "completed"
        }
        
        logger.info("Financial analysis workflow completed successfully")
        return results
    
    except Exception as e:
        logger.error(f"Workflow failed: {str(e)}", exc_info=True)
        return {
            "timestamp": datetime.now().isoformat(),
            "workflow_status": "failed",
            "error": str(e)
        }


# ========== Simplified Interface Functions ==========

def analyze_spending(financial_metrics: Dict) -> Dict:
    """Analyze spending patterns."""
    chain, parser = create_spending_analysis_chain()
    spending_input = {
        "spending_by_category": json.dumps(financial_metrics.get("spending_by_category", {}), indent=2),
        "anomalies": json.dumps(financial_metrics.get("anomalies", [])[:5], indent=2),
        "cash_flow": json.dumps(financial_metrics.get("cash_flow", {}), indent=2),
        "trends": json.dumps(financial_metrics.get("trends", {}), indent=2)
    }
    result = chain.run(**spending_input)
    try:
        return parser.parse(result).dict()
    except:
        return {"raw_output": result}


def predict_cashflow(financial_metrics: Dict, current_balance: float) -> Dict:
    """Predict cash flow."""
    spending_analysis = analyze_spending(financial_metrics)
    chain, parser = create_cashflow_prediction_chain()
    cashflow_input = {
        "cash_flow": json.dumps(financial_metrics.get("cash_flow", {}), indent=2),
        "spending_analysis": json.dumps(spending_analysis, indent=2),
        "trends": json.dumps(financial_metrics.get("trends", {}), indent=2),
        "current_balance": current_balance
    }
    result = chain.run(**cashflow_input)
    try:
        return parser.parse(result).dict()
    except:
        return {"raw_output": result}


def recommend_investments(
    financial_metrics: Dict,
    current_balance: float,
    available_funds: float
) -> Dict:
    """Recommend investment moves."""
    cashflow_pred = predict_cashflow(financial_metrics, current_balance)
    chain, parser = create_investment_recommendation_chain()
    investment_input = {
        "cashflow_prediction": json.dumps(cashflow_pred, indent=2),
        "available_funds": available_funds,
        "current_portfolio": "None"
    }
    result = chain.run(**investment_input)
    try:
        return parser.parse(result).dict()
    except:
        return {"raw_output": result}
