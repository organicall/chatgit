FROM python:3.12-slim

WORKDIR /app

# Install git for repository cloning
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create writable directories for cloud environments
RUN mkdir -p /tmp/workspace /tmp/tiktoken_cache && chmod 777 /tmp/workspace /tmp/tiktoken_cache

# Set environment variables
ENV WORKSPACE_DIR=/tmp/workspace
ENV TIKTOKEN_CACHE_DIR=/tmp/tiktoken_cache
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Expose port (Render overrides this via PORT)
EXPOSE 8000

# Use shell form to expand environment variable
CMD sh -c "uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}"
