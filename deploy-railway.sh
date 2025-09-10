#!/bin/bash

echo "🚀 Deploying PII Detection Service to Railway..."

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI not found. Installing..."
    npm install -g @railway/cli
fi

# Login to Railway (if not already logged in)
echo "🔐 Logging in to Railway..."
railway login

# Create a new project or link to existing one
echo "📦 Setting up Railway project..."
railway init

# Set environment variables
echo "🔧 Setting environment variables..."
if [ -f ".env" ]; then
    echo "Found .env file, uploading environment variables..."
    railway variables --load .env
else
    echo "⚠️  No .env file found. Remember to set GEMINI_API_KEY in Railway dashboard!"
fi

# Deploy the service
echo "🚢 Deploying to Railway..."
railway up

echo "✅ Deployment complete!"
echo "🌐 Your PII Detection service will be available at the Railway-provided URL"
echo "📋 Check Railway dashboard for logs and monitoring"
echo "🔑 Don't forget to set GEMINI_API_KEY in Railway dashboard if not set!"
