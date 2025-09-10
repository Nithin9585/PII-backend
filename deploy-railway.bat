@echo off
echo 🚀 Deploying PII Detection Service to Railway...

REM Check if Railway CLI is installed
where railway >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Railway CLI not found. Installing...
    npm install -g @railway/cli
)

REM Login to Railway
echo 🔐 Logging in to Railway...
railway login

REM Create a new project or link to existing one
echo 📦 Setting up Railway project...
railway init

REM Set environment variables
echo 🔧 Setting environment variables...
if exist ".env" (
    echo Found .env file, uploading environment variables...
    railway variables --load .env
) else (
    echo ⚠️  No .env file found. Remember to set GEMINI_API_KEY in Railway dashboard!
)

REM Deploy the service
echo 🚢 Deploying to Railway...
railway up

echo ✅ Deployment complete!
echo 🌐 Your PII Detection service will be available at the Railway-provided URL
echo 📋 Check Railway dashboard for logs and monitoring
echo 🔑 Don't forget to set GEMINI_API_KEY in Railway dashboard if not set!

pause
