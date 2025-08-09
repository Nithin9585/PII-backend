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

    # Simple risk scoring
    risk_score = min(
        100,
        len(entities) * 10
        + sum(30 if etype in ["AADHAAR", "PAN"] else 10 for etype in counts.keys()),
    )

    recommended_actions = []
    if "AADHAAR" in counts:
        recommended_actions.append("redact AADHAAR fully")
    if "PAN" in counts:
        recommended_actions.append("mask PAN partially")

    return {
        "counts": counts,
        "overall_risk_score": risk_score,
        "recommended_actions": recommended_actions
    }
