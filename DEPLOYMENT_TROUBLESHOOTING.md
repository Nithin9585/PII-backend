# PII Detection Service - Render & Railway Deployment Troubleshooting

## 🚨 Common Issues and Solutions

### 1. Build Error: "No matching distribution found for presided"
**Issue**: Typo in requirements file
**Solution**: ✅ Fixed! The typo `presided==3.0.10` has been corrected to `preshed==3.0.10`
- Updated `requirements-railway.txt` with clean, organized dependencies
- All package names verified and corrected

### 2. Memory Issues During Build
**Solution**: Use the minimal requirements file
```bash
# Copy requirements-minimal.txt to requirements-railway.txt
cp requirements-minimal.txt requirements-railway.txt
```

### 3. spaCy Model Download Issues
**Solutions**:
- The Dockerfile now handles model download failures gracefully
- Model will be downloaded at runtime if build fails
- Check Railway logs for spaCy download status

### 4. Port Configuration Issues
**Check**: Railway automatically sets the PORT environment variable
**Solution**: The app is configured to use `${PORT:-8000}`

### 5. Environment Variables
**Required**:
- `GEMINI_API_KEY`: Your Google Gemini API key

**Optional**:
- `PORT`: Automatically set by Railway
- `PYTHONPATH`: Usually not needed

### 6. Health Check Failures
**Check**: `/health` endpoint responds
**Timeout**: Set to 300 seconds for initial startup
**Logs**: Check Render/Railway logs for startup errors

### 7. Render-Specific Issues
**Build fails on Render**: 
- Ensure build command includes spaCy model download
- Check that `requirements-railway.txt` has correct package names
- Verify Python version compatibility (Render uses Python 3.9+ by default)

**Start command issues**:
- Use: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- Don't hardcode port numbers

## 🔧 Alternative Deployment Methods

### Method 1: Standard Deployment (Recommended)
```bash
railway up
```

### Method 2: With Minimal Dependencies
```bash
# Use minimal requirements
cp requirements-minimal.txt requirements-railway.txt
railway up
```

### Method 3: Docker-based Deployment
```bash
# Railway will use the Dockerfile automatically
railway up --dockerfile
```

## 📊 Resource Requirements

### Minimum:
- Memory: 512MB
- CPU: 0.5 vCPU
- Storage: 1GB

### Recommended:
- Memory: 1GB
- CPU: 1 vCPU
- Storage: 2GB

### For Production:
- Memory: 2GB
- CPU: 2 vCPU
- Storage: 4GB

## 🔍 Debugging Commands

### Check Service Status:
```bash
curl https://your-app.railway.app/health
```

### Test PII Detection:
```bash
curl -X POST https://your-app.railway.app/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"pages":[{"page_number":1,"spans":[{"text":"John Doe","position":{"x":0,"y":0,"width":100,"height":20}}]}]}'
```

### View API Documentation:
```
https://your-app.railway.app/docs
```

## 🚀 Deployment Checklist

- [ ] Fixed typo in requirements-railway.txt
- [ ] Set GEMINI_API_KEY environment variable
- [ ] Verified health endpoint works
- [ ] Tested PII detection endpoint
- [ ] Checked Railway logs for errors
- [ ] Configured custom domain (optional)
- [ ] Set up monitoring (optional)

## 📞 Support

If issues persist:
1. Check Railway logs
2. Verify environment variables
3. Test locally first
4. Check API documentation at `/docs`
5. Monitor resource usage in Railway dashboard
