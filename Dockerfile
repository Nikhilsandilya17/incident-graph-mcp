# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt-get/lists/*

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project configuration
COPY pyproject.toml README.md ./
RUN uv pip install --system . && uv pip install --system --force-reinstall redis>=5.0.0

# Copy source code
COPY src/ ./src/
COPY run_worker.py ./

ENV PYTHONUNBUFFERED=1