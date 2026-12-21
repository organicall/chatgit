FROM python:3.12-slim

WORKDIR /app

# Install git for repository cloning
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create writable directories for cloud environments (including HF Spaces non-root UID 1000)
RUN mkdir -p /tmp/workspace /tmp/hf_cache /tmp/tiktoken_cache && chmod 777 /tmp/workspace /tmp/hf_cache /tmp/tiktoken_cache

# Set environment variables
ENV WORKSPACE_DIR=/tmp/workspace
ENV HF_HOME=/tmp/hf_cache
ENV TIKTOKEN_CACHE_DIR=/tmp/tiktoken_cache
ENV PYTHONUNBUFFERED=1
ENV PORT=7860

# Expose port (7860 is Hugging Face Spaces' default; platforms can override via PORT)
EXPOSE 7860

# Use shell form to expand environment variable
CMD sh -c "uvicorn api:app --host 0.0.0.0 --port ${PORT:-7860}"
