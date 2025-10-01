# Python base image
FROM python:3.11-slim

# Install system dependencies for psycopg2 and build tools
RUN apt-get update && apt-get install -y --no-install-recommends     build-essential     libpq-dev     && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# The service listens on $PORT (set by Cloud Run). Default to 8080 for local.
ENV PORT=8080

# Health check endpoint is /healthz
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
