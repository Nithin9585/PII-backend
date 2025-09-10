#!/usr/bin/env python3
"""
Startup script for PII Detection Service with model pre-loading
"""
import os
import sys
import time
import logging
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def preload_models():
    """Pre-load heavy models to avoid timeout during first request"""
    logger.info("🚀 Starting PII Detection Service...")
    
    try:
        logger.info("📦 Pre-loading spaCy model...")
        import spacy
        nlp = spacy.load("en_core_web_sm")
        logger.info("✅ spaCy model loaded successfully")
        
        logger.info("📦 Pre-loading Presidio analyzers...")
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        from presidio_anonymizer import AnonymizerEngine
        
        # Create NLP configuration to prevent large model download
        nlp_configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
        }
        
        nlp_engine_provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
        nlp_engine = nlp_engine_provider.create_engine()
        analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
        anonymizer = AnonymizerEngine()
        logger.info("✅ Presidio engines loaded successfully")
        
        logger.info("📦 Pre-loading custom recognizers...")
        from app.services.indian_recognizers import (
            AadhaarRecognizer,
            PANRecognizer,
            IndianPhoneRecognizer,
        )
        analyzer.registry.add_recognizer(AadhaarRecognizer())
        analyzer.registry.add_recognizer(PANRecognizer())
        analyzer.registry.add_recognizer(IndianPhoneRecognizer())
        logger.info("✅ Custom recognizers loaded successfully")
        
        # Initialize the PII detector once
        logger.info("📦 Pre-initializing PII detector...")
        from app.services.pii_detector import PIIDetector
        detector = PIIDetector()
        logger.info("✅ PII detector initialized successfully")
        
        logger.info("🎉 All models pre-loaded successfully!")
        
    except Exception as e:
        logger.error(f"❌ Model pre-loading failed: {e}")
        raise

def main():
    """Start the server with pre-loaded models"""
    # Pre-load models first
    preload_models()
    
    # Start the server
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    
    logger.info(f"🌟 Starting FastAPI server on port {port}...")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        workers=1,
        timeout_keep_alive=120,
        log_level="info"
    )

if __name__ == "__main__":
    main()
