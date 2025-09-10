#!/bin/bash

# Railway startup script for PII Detection service
echo "🚀 Starting PII Detection Service on Railway..."

# Print environment info
echo "Python version: $(python --version)"
echo "Port: ${PORT:-8000}"

# Download spaCy model if not present
echo "📦 Ensuring spaCy model is available..."
python -c "import spacy; spacy.load('en_core_web_sm')" 2>/dev/null || python -m spacy download en_core_web_sm

# Start the application
echo "🌟 Starting FastAPI application..."
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port ${PORT:-8000} \
    --workers 1 \
    --log-level info \
    --access-log
