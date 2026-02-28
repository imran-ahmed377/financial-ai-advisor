# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Upgrade pip to latest version for better dependency resolution
RUN pip install --upgrade pip

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy project code
COPY src/ ./src/
COPY data/ ./data/

# Expose Streamlit port
EXPOSE 8501

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Create entrypoint script to wait for DB before starting Streamlit
RUN echo '#!/bin/bash\n\
    set -e\n\
    echo "Waiting for PostgreSQL..."\n\
    until pg_isready -h $DATABASE_HOST -p 5432; do\n\
    echo "PostgreSQL is unavailable - sleeping"\n\
    sleep 1\n\
    done\n\
    echo "PostgreSQL is up - executing command"\n\
    exec "$@"' > /app/wait-for-db.sh && chmod +x /app/wait-for-db.sh

# Run Streamlit app
ENTRYPOINT ["/app/wait-for-db.sh"]
CMD ["streamlit", "run", "src/app.py"]
