FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps for spaCy/Presidio (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first for better caching
COPY requirements-railway.txt /app/requirements-railway.txt
RUN pip install --upgrade pip && pip install -r /app/requirements-railway.txt

# Download spaCy model (with retry logic)
RUN python -m spacy download en_core_web_sm || echo "spaCy model will be downloaded at runtime"

# Copy application
COPY app /app/app

# Expose FastAPI port
EXPOSE 8000

# Default command - Use PORT environment variable from Railway
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]


