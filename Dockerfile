FROM python:3.10-slim

# Metadata
LABEL maintainer="MailMind"
LABEL description="AI Email Triage RL Environment"
LABEL version="1.0.0"

# Environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

# Working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY app.py .
COPY openenv.yaml .
COPY inference.py .
COPY env/ ./env/
COPY data/ ./data/
COPY frontend/ ./frontend/

# Expose port
EXPOSE 7860

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:7860/ || exit 1

# Single entrypoint — no multiple processes

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]

# CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
