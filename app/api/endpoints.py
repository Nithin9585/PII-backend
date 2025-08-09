from typing import Dict, Any, Optional
import logging

from fastapi import APIRouter, HTTPException
from starlette.config import Config

from ..models import AnalyzeRequest, AnalyzeResponse
from ..services.pii_detector import PIIDetector
from ..services.llm_validator import LLMValidator

router = APIRouter()
# Lazy init heavy services to keep health/GET responsive
pii_detector: Optional[PIIDetector] = None

# Load from .env (if present) and environment
_config = Config(".env")
_gemini_api_key = _config("GEMINI_API_KEY", default=_config("GOOGLE_API_KEY", default=""))
llm_validator: Optional[LLMValidator] = None


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_document(request: AnalyzeRequest):
    """Main endpoint for PII analysis."""
    try:
        global pii_detector, llm_validator
        # Extract all spans from all pages
        all_spans = []
        for page in request.pages:
            all_spans.extend(page.spans)

        # Ensure detector is initialized on first use
        detector = pii_detector or PIIDetector()
        if pii_detector is None:
            pii_detector = detector

        entities = detector.detect_entities(
            spans=all_spans,
            entities_to_detect=request.options.get("entities_to_detect", []),
        )

        # LLM validation if requested
        validator = llm_validator or (
            LLMValidator(api_key=_gemini_api_key) if _gemini_api_key else None
        )
        if llm_validator is None and validator is not None:
            llm_validator = validator
        if request.options.get("use_llm_validation", False) and validator is not None:
            context_text = " ".join([span.text for span in all_spans])
            entities = await validator.validate_entities(entities, context_text)
        elif request.options.get("use_llm_validation", False) and validator is None:
            # Surface a non-fatal warning if LLM requested but not configured
            logging.info(
                "LLM validation requested but GEMINI_API_KEY/GOOGLE_API_KEY is not set"
            )

        # Generate summary
        summary = _generate_summary(entities)

        return AnalyzeResponse(
            document_id=request.document_id,
            entities=entities,
            summary=summary,
            warnings=(
                ["LLM validation requested but unavailable: set GEMINI_API_KEY"]
                if request.options.get("use_llm_validation", False) and validator is None
                else []
            ),
        )

    except Exception as e:
        logging.exception("Analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "pii-detection"}

def _generate_summary(entities: list) -> Dict[str, Any]:
    """Generate summary statistics."""
    counts = {}
    for entity in entities:
        counts[entity.type] = counts.get(entity.type, 0) + 1

    # Enhanced risk scoring for healthcare context
    risk_score = 0
    high_risk_entities = ["AADHAAR", "PAN", "MEDICAL_RECORD_NUMBER", "PATIENT_ID", "INSURANCE_NUMBER"]
    medium_risk_entities = ["DATE_OF_BIRTH", "MEDICAL_CONDITION", "MEDICATION", "TREATMENT_INFO"]
    low_risk_entities = ["NAME", "PHONE", "EMAIL", "ADDRESS", "AGE", "SEX", "GENDER", "ACCOUNT_NUMBER"]
    
    for entity_type, count in counts.items():
        if entity_type in high_risk_entities:
            risk_score += count * 30  # High impact for critical identifiers
        elif entity_type in medium_risk_entities:
            risk_score += count * 20  # Medium impact for PHI
        elif entity_type in low_risk_entities:
            risk_score += count * 10  # Lower impact for general PII
        else:
            risk_score += count * 15  # Default scoring
    
    # Cap at 100
    risk_score = min(100, risk_score)

    recommended_actions = []
    if "AADHAAR" in counts:
        recommended_actions.append("redact AADHAAR fully")
    if "PAN" in counts:
        recommended_actions.append("mask PAN partially")
    if "MEDICAL_RECORD_NUMBER" in counts:
        recommended_actions.append("secure medical record numbers")
    if "PATIENT_ID" in counts:
        recommended_actions.append("protect patient identifiers")
    if "INSURANCE_NUMBER" in counts:
        recommended_actions.append("mask insurance information")
    if any(t in counts for t in ["MEDICAL_CONDITION", "MEDICATION", "TREATMENT_INFO"]):
        recommended_actions.append("redact Protected Health Information (PHI)")
    if "DATE_OF_BIRTH" in counts:
        recommended_actions.append("mask birth dates (HIPAA requirement)")

    # Determine compliance category
    compliance_category = "LOW"
    if any(t in counts for t in high_risk_entities):  # Any high-risk entity makes it CRITICAL
        compliance_category = "CRITICAL"
    elif any(t in counts for t in medium_risk_entities):
        compliance_category = "HIGH"
    elif counts:
        compliance_category = "MEDIUM"

    return {
        "counts": counts,
        "overall_risk_score": risk_score,
        "compliance_category": compliance_category,
        "recommended_actions": recommended_actions,
        "total_entities": len(entities),
        "hipaa_relevant": any(t in counts for t in medium_risk_entities + high_risk_entities)
    }
