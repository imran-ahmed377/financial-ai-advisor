# Financial AI Advisor

An intelligent financial advisory platform powered by OpenAI GPT-4 that analyzes transactions, predicts cash flow, and recommends investments. Features human-in-the-loop approval for safe, reliable financial insights.

> **Demo Application**: This is a demonstration project. AI recommendations are suggestions only and should not replace professional financial advice.

## Features

- **Data Upload**: Upload transaction data (CSV/JSON) with validation
- **AI Analysis**: Spending pattern detection, cash flow prediction, and investment recommendations via OpenAI + LangChain
- **Human-in-the-Loop**: Review and approve/reject AI suggestions before they're finalized
- **Visualization**: Interactive charts showing spending trends and cash flow predictions
- **Audit Trail**: All recommendations and approvals are logged to PostgreSQL database

## Tech Stack

- **Frontend**: Streamlit (interactive web interface)
- **Backend**: Python, FastAPI-style separation of concerns
- **AI**: OpenAI GPT-4, LangChain for multi-step workflows
- **Database**: PostgreSQL for persistence
- **Visualization**: Plotly for interactive charts
- **Containerization**: Docker & Docker Compose

## Quick Start

### Prerequisites
- **Docker** & **Docker Compose** installed ([Install Docker](https://docs.docker.com/get-docker/))
- **OpenAI API key** ([Get API Key](https://platform.openai.com/account/api-keys))
- Git (for cloning the repository)

### Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/imran-ahmed377/financial-ai-advisor.git
   cd financial-ai-advisor
   ```

2. **Create environment file**:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and add your OpenAI API key:
   ```env
   OPENAI_API_KEY=sk-proj-your-actual-api-key-here
   ```

3. **Start the application**:
   ```bash
   docker-compose up --build
   ```
   First run may take 2-3 minutes to download and build containers.

4. **Access the application**:
   - Open your browser and navigate to: **http://localhost:8501**
   - Database Admin UI (pgAdmin): **http://localhost:5050** (if configured)

### First Time Usage

1. Upload sample transaction data: `data/sample_transactions.csv`
2. Wait for AI analysis (takes 30-60 seconds)
3. Review AI suggestions in the "Review Recommendations" section
4. Approve or reject each recommendation with optional notes
5. Download the final report

## Project Structure

```
├── src/                      # Application code
│   ├── app.py               # Main Streamlit application
│   ├── data_pipeline.py     # CSV/JSON parsing and validation
│   ├── financial_metrics.py # Spending aggregation and trend analysis
│   ├── ai_analysis.py       # LangChain AI chains
│   ├── ai_safety.py         # Safety guardrails for AI outputs
│   ├── models.py            # SQLAlchemy ORM models
│   ├── db.py                # Database access layer
│   └── visualization.py     # Plotly visualization functions
├── data/                     # Sample data
│   ├── sample_transactions.csv
│   └── schema.sql           # PostgreSQL schema
├── tests/                    # Unit and integration tests
├── docker/                   # Docker configuration
│   ├── Dockerfile
│   └── docker-compose.yml
├── scripts/                  # Utility scripts
├── requirements.txt          # Python dependencies
└── .env.example              # Environment template
```

## How It Works

### 1. Data Upload
- Upload transaction CSV/JSON files
- System validates data format and completeness
- Data is stored securely in PostgreSQL

### 2. AI Analysis
The AI analyzes your financial data in three ways:
- **Spending Analysis**: Identify spending patterns and anomalies
- **Cash Flow Prediction**: Forecast balance for next 30/60 days
- **Investment Recommendations**: Suggest allocation based on your profile

### 3. Human Review
- Review all AI-generated recommendations
- Approve, reject, or modify with notes
- Ensures AI assists, not replaces, human judgment

### 4. Audit Trail
- All recommendations and approvals logged
- Complete history for compliance and accountability
- Download final report with approved recommendations

## Development

### Running Tests
```bash
docker-compose exec streamlit pytest tests/ -v
```

### Local Development (without Docker)
```bash
# Install dependencies
pip install -r requirements.txt

# Configure .env with your local database
# DATABASE_URL=postgresql://user:password@localhost:5432/dbname

# Run the app
streamlit run src/app.py
```

### Project Commands
```bash
# Stop containers
docker-compose down

# View logs
docker-compose logs -f streamlit

# Rebuild containers
docker-compose build --no-cache

# Run in detached mode
docker-compose up -d
```

## Important Notes

⚠️ **Disclaimer**: 
- This is a **demonstration project** for educational purposes only
- AI recommendations are suggestions; humans must make final decisions
- Not a replacement for professional financial advice
- Always consult with qualified financial advisors before making decisions

## Troubleshooting

### Port Already in Use
```bash
# Change port in docker-compose.yml if 8501 is taken
```

### Database Connection Issues
- Verify PostgreSQL container is running: `docker-compose ps`
- Check `.env` DATABASE_URL is correct
- Wait 10 seconds for database to initialize on first run

### OpenAI API Errors
- Verify API key is correct in `.env`
- Check API key has sufficient credits
- Ensure network connectivity to OpenAI

## License

MIT

## Contributing

Contributions welcome! Please feel free to submit issues or pull requests.
