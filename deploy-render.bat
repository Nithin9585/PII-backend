@echo off
echo 🚀 Deploying PII Detection Service to Render...

echo.
echo 📋 Render Deployment Steps:
echo 1. Go to https://render.com
echo 2. Click 'New' -^> 'Web Service'
echo 3. Connect your GitHub repository
echo 4. Select the pii-detection-service directory
echo 5. Configure the following settings:
echo.
echo    Build Command:
echo    pip install -r requirements-railway.txt ^&^& python -m spacy download en_core_web_sm
echo.
echo    Start Command:
echo    uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1
echo.
echo    Environment Variables:
echo    GEMINI_API_KEY=your_gemini_api_key_here
echo.
echo 6. Click 'Create Web Service'
echo.
echo ✅ Your service will be deployed and given a URL like:
echo    https://your-service-name.onrender.com
echo.
echo 🔧 After deployment, test with:
echo    curl https://your-service-name.onrender.com/health

pause
