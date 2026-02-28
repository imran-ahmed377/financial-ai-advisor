"""
Main Streamlit application for AI-assisted budgeting and investment planning.

Provides a multi-page interface with:
1. Data Upload & Review
2. AI Analysis Results
3. Human Approval Workflow
4. Final Report Generation
"""

import streamlit as st
import pandas as pd
import json
from datetime import datetime
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from data_pipeline import process_upload, ValidationReport
from financial_metrics import FinancialMetrics
from ai_analysis import run_analysis_workflow
from ai_safety import add_compliance_disclaimer, log_ai_decision, validate_ai_response
from visualization import (
    plot_spending_by_category, 
    plot_cash_flow_prediction,
    plot_spending_anomalies
)


# ========== Page Configuration ==========

st.set_page_config(
    page_title="💰 Financial AI Assistant",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling
st.markdown("""
    <style>
    .main { padding: 20px; }
    .stMetric { border: 1px solid #ddd; padding: 10px; border-radius: 5px; }
    </style>
""", unsafe_allow_html=True)


# ========== Session State Initialization ==========

def init_session_state():
    """Initialize session state variables."""
    if "page" not in st.session_state:
        st.session_state.page = "Upload"
    
    if "uploaded_data" not in st.session_state:
        st.session_state.uploaded_data = None
    
    if "validation_report" not in st.session_state:
        st.session_state.validation_report = None
    
    if "financial_metrics" not in st.session_state:
        st.session_state.financial_metrics = None
    
    if "ai_analysis" not in st.session_state:
        st.session_state.ai_analysis = None
    
    if "recommendations_status" not in st.session_state:
        st.session_state.recommendations_status = {}
    
    if "final_report" not in st.session_state:
        st.session_state.final_report = None


init_session_state()


# ========== Page 1: Data Upload & Review ==========

def page_upload():
    """Data upload and validation page."""
    st.title("📥 Step 1: Upload Transaction Data")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        Upload your financial transaction data (CSV or JSON format).
        
        **Required columns:**
        - Date (e.g., 2026-02-01)
        - Category (e.g., Groceries, Salary)
        - Amount (e.g., 45.30)
        - Description (optional)
        """)
    
    with col2:
        st.info("💡 Demo: Upload sample data to see AI in action")
    
    # File upload widget
    uploaded_file = st.file_uploader(
        "Choose file",
        type=["csv", "json"],
        help="CSV or JSON file with transaction data"
    )
    
    if uploaded_file:
        file_type = "csv" if uploaded_file.name.endswith(".csv") else "json"
        
        # Save temp file and process
        temp_path = f"/tmp/{uploaded_file.name}"
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        try:
            with st.spinner("Processing file..."):
                validated_data, report = process_upload(temp_path, file_type)
            
            st.session_state.uploaded_data = validated_data
            st.session_state.validation_report = report
            
            # Display results
            st.success(f"✅ File processed successfully!")
            
            # Show summary
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Rows", report.summary()["total_rows"])
            with col2:
                st.metric("Valid Rows", report.summary()["valid_rows"])
            with col3:
                st.metric("Invalid Rows", report.summary()["invalid_rows"])
            with col4:
                st.metric("Success Rate", report.summary()["success_rate"])
            
            # Show data preview
            st.subheader("Data Preview (First 10 rows)")
            if validated_data:
                df_preview = pd.DataFrame(validated_data[:10])
                st.dataframe(df_preview, use_container_width=True)
            
            # Show errors if any
            if report.invalid_rows:
                with st.expander("❌ View Validation Errors"):
                    for error in report.invalid_rows[:5]:
                        st.warning(f"Row {error['row']}: {error['error']}")
                    if len(report.invalid_rows) > 5:
                        st.info(f"... and {len(report.invalid_rows) - 5} more errors")
            
            # Proceed button
            if st.button("✅ Proceed to Analysis", key="upload_proceed"):
                st.session_state.page = "Analysis"
                st.rerun()
        
        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")


# ========== Page 2: AI Analysis Results ==========

def page_analysis():
    """AI analysis results page."""
    st.title("🤖 Step 2: AI Analysis Results")
    
    if st.session_state.uploaded_data is None:
        st.warning("⚠️ Please upload data first")
        if st.button("← Go Back to Upload"):
            st.session_state.page = "Upload"
            st.rerun()
        return
    
    # Calculate metrics
    if st.session_state.financial_metrics is None:
        with st.spinner("Calculating financial metrics..."):
            try:
                metrics = FinancialMetrics(st.session_state.uploaded_data)
                st.session_state.financial_metrics = metrics.get_summary()
            except Exception as e:
                st.error(f"Error calculating metrics: {str(e)}")
                return
    
    # Run AI analysis
    if st.session_state.ai_analysis is None:
        with st.spinner("🧠 Running AI analysis (this may take 30-60 seconds)..."):
            try:
                analysis = run_analysis_workflow(
                    st.session_state.financial_metrics,
                    current_balance=5000.0,
                    available_funds=1000.0
                )
                st.session_state.ai_analysis = analysis
            except Exception as e:
                st.error(f"AI analysis failed: {str(e)}")
                st.info("Make sure OPENAI_API_KEY environment variable is set")
                return
    
    analysis = st.session_state.ai_analysis
    
    # Tabs for different analysis views
    tab1, tab2, tab3, tab4 = st.tabs(["💰 Spending", "📈 Cash Flow", "🚀 Investments", "📊 Raw Analysis"])
    
    with tab1:
        st.subheader("Spending Analysis")
        
        if "spending_analysis" in analysis:
            spending = analysis["spending_analysis"]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Key Findings:**")
                for finding in spending.get("key_findings", []):
                    st.write(f"• {finding}")
                
                st.write("**Top Categories:**")
                for cat in spending.get("top_categories", []):
                    st.write(f"• {cat}")
            
            with col2:
                st.write("**Spending Health:**")
                st.info(spending.get("summary", "Analysis complete"))
                
                st.write("**Positive Habits:**")
                for note in spending.get("positive_notes", []):
                    st.write(f"✅ {note}")
            
            st.write("**Concerns:**")
            for concern in spending.get("concerns", []):
                st.warning(f"⚠️ {concern}")
        
        # Visualization
        try:
            fig = plot_spending_by_category(st.session_state.uploaded_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        except:
            pass
    
    with tab2:
        st.subheader("Cash Flow Prediction")
        
        if "cashflow_prediction" in analysis:
            cashflow = analysis["cashflow_prediction"]
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "30-Day Balance",
                    f"${cashflow.get('predicted_30_day_balance', 0):,.2f}"
                )
            with col2:
                st.metric(
                    "60-Day Balance",
                    f"${cashflow.get('predicted_60_day_balance', 0):,.2f}"
                )
            with col3:
                confidence = cashflow.get("confidence_level", "N/A").upper()
                st.metric("Confidence", confidence)
            
            st.write("**Risk Factors:**")
            for risk in cashflow.get("risk_factors", []):
                st.write(f"⚠️ {risk}")
            
            st.write("**Opportunities:**")
            for opp in cashflow.get("opportunities", []):
                st.write(f"✅ {opp}")
            
            st.info(f"**Recommendation:** {cashflow.get('recommendation', 'N/A')}")
    
    with tab3:
        st.subheader("Investment Recommendations")
        
        if "investment_recommendations" in analysis:
            invest = analysis["investment_recommendations"]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    "Suggested Allocation",
                    f"${invest.get('total_suggested_allocation', 0):,.2f}"
                )
            
            with col2:
                risk = invest.get("risk_level", "N/A").upper()
                st.metric("Risk Level", risk)
            
            st.write("**Recommendations:**")
            for rec in invest.get("recommendations", []):
                with st.expander(f"{rec.get('name', 'Investment')} - ${rec.get('amount', 0):,.2f}"):
                    st.write(f"**Type:** {rec.get('type', 'N/A')}")
                    st.write(f"**Rationale:** {rec.get('rationale', 'N/A')}")
            
            st.warning("⚠️ **Disclaimer:** These are suggestions only. Always consult a financial advisor before investing.")
            st.info(invest.get("disclaimer", ""))
    
    with tab4:
        st.subheader("Raw AI Analysis")
        st.json(analysis)
    
    # Token usage
    if "token_usage" in analysis:
        st.metric("Tokens Used", f"{analysis['token_usage'].get('total_tokens', 0)} (Cost: ${analysis['token_usage'].get('cost_usd', 0):.4f})")
    
    # Navigation
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            st.session_state.page = "Upload"
            st.rerun()
    with col2:
        if st.button("Approve Recommendations →", key="analysis_approve"):
            st.session_state.page = "Approval"
            st.rerun()


# ========== Page 3: Approval Workflow ==========

def page_approval():
    """Human approval workflow page."""
    st.title("✅ Step 3: Review & Approve Recommendations")
    
    if st.session_state.ai_analysis is None:
        st.warning("Please complete analysis first")
        if st.button("← Go Back"):
            st.session_state.page = "Analysis"
            st.rerun()
        return
    
    analysis = st.session_state.ai_analysis
    
    # Extract all recommendations
    recommendations = []
    
    # From spending analysis
    if "spending_analysis" in analysis:
        spending = analysis["spending_analysis"]
        for concern in spending.get("concerns", []):
            recommendations.append({
                "id": f"spending_{len(recommendations)}",
                "type": "Spending Adjustment",
                "description": concern,
                "impact": "Reduce monthly expenses",
                "reasoning": "Identified during spending analysis"
            })
    
    # From cash flow prediction
    if "cashflow_prediction" in analysis:
        cashflow = analysis["cashflow_prediction"]
        rec = cashflow.get("recommendation", "")
        if rec:
            recommendations.append({
                "id": f"cashflow_{len(recommendations)}",
                "type": "Cash Flow Management",
                "description": rec,
                "impact": "Improve financial stability",
                "reasoning": cashflow.get("summary", "")
            })
    
    # From investment
    if "investment_recommendations" in analysis:
        invest = analysis["investment_recommendations"]
        for rec in invest.get("recommendations", []):
            recommendations.append({
                "id": f"invest_{len(recommendations)}",
                "type": "Investment Move",
                "description": f"Allocate ${rec.get('amount', 0):,.2f} to {rec.get('name', 'Investment')}",
                "impact": f"Potential growth opportunity",
                "reasoning": rec.get("rationale", "")
            })
    
    # Display recommendations
    st.subheader(f"Total Recommendations: {len(recommendations)}")
    
    for i, rec in enumerate(recommendations):
        with st.expander(f"{rec['type']}: {rec['description'][:50]}...", expanded=(i == 0)):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.write(f"**Type:** {rec['type']}")
                st.write(f"**Description:** {rec['description']}")
                st.write(f"**Impact:** {rec['impact']}")
                st.write(f"**Reasoning:** {rec['reasoning']}")
                
                # Notes field
                user_notes = st.text_area(
                    f"Your notes for {rec['id']}",
                    key=f"notes_{rec['id']}",
                    height=100
                )
            
            with col2:
                col_approve, col_reject = st.columns(2)
                with col_approve:
                    if st.button("✅ Approve", key=f"approve_{rec['id']}", use_container_width=True):
                        st.session_state.recommendations_status[rec['id']] = {
                            "status": "approved",
                            "notes": user_notes,
                            "timestamp": datetime.now().isoformat()
                        }
                        st.success("Approved!")
                
                with col_reject:
                    if st.button("❌ Reject", key=f"reject_{rec['id']}", use_container_width=True):
                        st.session_state.recommendations_status[rec['id']] = {
                            "status": "rejected",
                            "notes": user_notes,
                            "timestamp": datetime.now().isoformat()
                        }
                        st.warning("Rejected")
    
    # Summary
    approved_count = len([v for v in st.session_state.recommendations_status.values() if v["status"] == "approved"])
    rejected_count = len([v for v in st.session_state.recommendations_status.values() if v["status"] == "rejected"])
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Approved", approved_count)
    with col2:
        st.metric("Rejected", rejected_count)
    with col3:
        st.metric("Pending", len(recommendations) - approved_count - rejected_count)
    
    # Navigation
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            st.session_state.page = "Analysis"
            st.rerun()
    with col2:
        if st.button("Generate Final Report →", key="approval_generate"):
            st.session_state.page = "Report"
            st.rerun()


# ========== Page 4: Final Report ==========

def page_report():
    """Final report page with download option."""
    st.title("📄 Step 4: Final Report")
    
    # Generate report
    report = {
        "generated_at": datetime.now().isoformat(),
        "financial_summary": st.session_state.financial_metrics,
        "ai_analysis": st.session_state.ai_analysis,
        "approvals": st.session_state.recommendations_status
    }
    
    st.session_state.final_report = report
    
    # Display report
    st.subheader("Approval Summary")
    
    approved_items = [
        (k, v) for k, v in st.session_state.recommendations_status.items()
        if v["status"] == "approved"
    ]
    rejected_items = [
        (k, v) for k, v in st.session_state.recommendations_status.items()
        if v["status"] == "rejected"
    ]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**✅ Approved Actions:**")
        for item_id, item in approved_items:
            st.success(f"• {item_id}")
            if item.get("notes"):
                st.caption(f"Notes: {item['notes']}")
    
    with col2:
        st.write("**❌ Rejected Actions:**")
        for item_id, item in rejected_items:
            st.error(f"• {item_id}")
            if item.get("notes"):
                st.caption(f"Notes: {item['notes']}")
    
    # Next steps
    st.subheader("📋 Next Steps")
    st.write("""
    1. Review your approved actions above
    2. Implement the approved budget adjustments
    3. Monitor your spending against new targets
    4. Consider the investment recommendations (consult advisor first)
    5. Return in 30 days to review progress
    """)
    
    # Download report
    st.subheader("Download Report")
    report_json = json.dumps(report, indent=2, default=str)
    
    st.download_button(
        label="📥 Download Report (JSON)",
        data=report_json,
        file_name=f"financial_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json"
    )
    
    # Navigation
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back"):
            st.session_state.page = "Approval"
            st.rerun()
    with col2:
        if st.button("Start Over", key="report_reset"):
            # Reset state
            st.session_state.uploaded_data = None
            st.session_state.validation_report = None
            st.session_state.financial_metrics = None
            st.session_state.ai_analysis = None
            st.session_state.recommendations_status = {}
            st.session_state.final_report = None
            st.session_state.page = "Upload"
            st.rerun()


# ========== Main App Router ==========

def main():
    """Main application router."""
    # Sidebar navigation
    st.sidebar.title("💰 Financial AI Assistant")
    
    pages = {
        "Upload": page_upload,
        "Analysis": page_analysis,
        "Approval": page_approval,
        "Report": page_report
    }
    
    # Page selector
    st.sidebar.radio(
        "Navigation",
        pages.keys(),
        key="page_select",
        on_change=lambda: setattr(st.session_state, "page", st.session_state.page_select)
    )
    
    # Progress indicator
    st.sidebar.markdown("---")
    st.sidebar.write("**Progress:**")
    col1, col2 = st.sidebar.columns(2)
    with col1:
        st.metric("Step", f"{list(pages.keys()).index(st.session_state.page) + 1}/4")
    with col2:
        st.metric("Status", st.session_state.page)
    
    # Help section
    with st.sidebar.expander("❓ Help"):
        st.write("""
        **How to use:**
        1. Upload your transaction data (CSV/JSON)
        2. Review AI analysis and insights
        3. Approve or reject recommendations
        4. Download final report
        
        **Tips:**
        - Use realistic sample data for best results
        - Review all recommendations carefully
        - Ask a financial advisor before investing
        """)
    
    # Run selected page
    pages[st.session_state.page]()


if __name__ == "__main__":
    main()
