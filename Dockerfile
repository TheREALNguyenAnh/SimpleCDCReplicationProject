FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY cdc_replicator/ ./cdc_replicator/
COPY run_replicator.py .
COPY config.yaml .

# Create directories for offset and history files
RUN mkdir -p /tmp/cdc

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Run the application
CMD ["python", "run_replicator.py"]
