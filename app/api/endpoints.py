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
    # --- Label normalization mapping ---
    LABEL_MAP = {
        "EMAIL_ADDRESS": "EMAIL",
        "PHONE_NUMBER": "PHONE",
        "ADDRESS": "ADDRESS",
        "NAME": "NAME",
        "AADHAAR": "AADHAAR",
        "PAN": "PAN",
        "DATE_OF_BIRTH": "DATE_OF_BIRTH",
        "MEDICAL_RECORD_NUMBER": "MEDICAL_RECORD_NUMBER",
        "PATIENT_ID": "PATIENT_ID",
        "INSURANCE_NUMBER": "INSURANCE_NUMBER",
        "MEDICAL_CONDITION": "MEDICAL_CONDITION",
        "MEDICATION": "MEDICATION",
        "TREATMENT_INFO": "TREATMENT_INFO",
        "ACCOUNT_NUMBER": "ACCOUNT_NUMBER",
        "SIGNATURE": "SIGNATURE"
    }

    # --- Compliance mapping ---
    COMPLIANCE_MAP = {
        "AADHAAR": ["UIDAI"],
        "PAN": ["UIDAI"],
        "DATE_OF_BIRTH": ["HIPAA", "GDPR"],
        "MEDICAL_CONDITION": ["HIPAA"],
        "MEDICATION": ["HIPAA"],
        "EMAIL": ["GDPR", "PCI DSS"],
        "PHONE": ["GDPR", "PCI DSS"],
        "ADDRESS": ["GDPR"],
        "ACCOUNT_NUMBER": ["PCI DSS"],
        "INSURANCE_NUMBER": ["HIPAA"],
        "PATIENT_ID": ["HIPAA"],
    }

    # --- Risk weights ---
    RISK_WEIGHTS = {
        "AADHAAR": 30,
        "PAN": 30,
        "MEDICAL_RECORD_NUMBER": 30,
        "PATIENT_ID": 30,
        "INSURANCE_NUMBER": 30,
        "DATE_OF_BIRTH": 20,
        "MEDICAL_CONDITION": 20,
        "MEDICATION": 20,
        "TREATMENT_INFO": 20,
        "NAME": 10,
        "PHONE": 10,
        "EMAIL": 10,
        "ADDRESS": 10,
        "AGE": 10,
        "SEX": 10,
        "GENDER": 10,
        "ACCOUNT_NUMBER": 10,
        "SIGNATURE": 10
    }
    try:
        global pii_detector, llm_validator
        # --- Layer 1: Primary Detection (Rule-based/NLP) ---
        all_spans = []
        for page in request.pages:
            all_spans.extend(page.spans)

        detector = pii_detector or PIIDetector()
        if pii_detector is None:
            pii_detector = detector

        # Fast, deterministic detection
        candidate_entities = detector.detect_entities(
            spans=all_spans,
            entities_to_detect=None,
        )

        # --- Layer 2: LLM Validation & Correction ---
        false_positives = []
        validator = llm_validator or (
            LLMValidator(api_key=_gemini_api_key) if _gemini_api_key else None
        )
        if llm_validator is None and validator is not None:
            llm_validator = validator

        if request.options.get("use_llm_validation", False) and validator is not None:
            context_text = " ".join([span.text for span in all_spans])
            # LLM validates, corrects, filters, and enforces masking
            entities, false_positives = await validator.validate_entities(candidate_entities, context_text, detector)
        else:
            entities = candidate_entities
            if request.options.get("use_llm_validation", False) and validator is None:
                logging.info("LLM validation requested but GEMINI_API_KEY/GOOGLE_API_KEY is not set")

        # --- Aggregation & Post-Processing ---
        def normalize_type(entity_type):
            val = entity_type.value if hasattr(entity_type, 'value') else str(entity_type)
            return LABEL_MAP.get(val, val)

        def mask_value(entity):
            t = normalize_type(entity.type)
            v = entity.value
            if t == "AADHAAR":
                digits = ''.join([c for c in v if c.isdigit()])
                if len(digits) >= 4:
                    return "***-***-" + digits[-4:]
                return "***"
            elif t == "EMAIL":
                parts = v.split('@')
                if len(parts) == 2:
                    return parts[0][:2] + "***@***" + parts[1][-4:]
                return "***"
            elif t == "NAME":
                return v[:3] + "*****" if len(v) > 3 else "***"
            elif t == "PHONE":
                digits = ''.join([c for c in v if c.isdigit()])
                if len(digits) >= 4:
                    return "***-***-" + digits[-4:]
                return "***"
            elif t == "DATE_OF_BIRTH":
                return "***"
            return "***"

        cleaned = []
        seen = set()
        address_entities = []
        for e in entities:
            t = normalize_type(e.type)
            key = (t, e.value, tuple(e.source_span_ids), tuple([e.bbox.x1, e.bbox.y1, e.bbox.x2, e.bbox.y2]))
            if key in seen:
                continue
            seen.add(key)
            e.type = t
            e.redacted_value = mask_value(e)
            if t == "ADDRESS":
                address_entities.append(e)
            else:
                cleaned.append(e)
        def bbox_overlap(b1, b2):
            return not (b1.x2 < b2.x1 or b1.x1 > b2.x2 or b1.y2 < b2.y1 or b1.y1 > b2.y2)
        merged_addresses = []
        for addr in address_entities:
            merged = False
            for m in merged_addresses:
                if bbox_overlap(addr.bbox, m.bbox):
                    m.value += "; " + addr.value
                    m.redacted_value += "; " + addr.redacted_value
                    m.source_span_ids = list(set(m.source_span_ids + addr.source_span_ids))
                    merged = True
                    break
            if not merged:
                merged_addresses.append(addr)
        cleaned.extend(merged_addresses)

        fp_cleaned = []
        fp_seen = set()
        for fp in false_positives:
            fp_type = normalize_type(fp.get("type"))
            k = (fp_type, fp.get("reason"))
            if k in fp_seen:
                continue
            fp_seen.add(k)
            fp_cleaned.append({"type": fp_type, "reason": fp.get("reason")})

        def generate_compliance_actions(counts):
            actions = []
            for t in counts:
                if t == "AADHAAR":
                    actions.append("mask Aadhaar (UIDAI compliance)")
                if t == "DATE_OF_BIRTH":
                    actions.append("mask birth dates (HIPAA/GDPR compliance)")
                if t == "EMAIL":
                    actions.append("mask email (GDPR/PCI DSS compliance)")
                if t == "ADDRESS":
                    actions.append("mask address (GDPR compliance)")
                if t == "PHONE":
                    actions.append("mask phone (GDPR/PCI DSS compliance)")
                if t == "MEDICAL_CONDITION":
                    actions.append("redact medical condition (HIPAA compliance)")
                if t == "MEDICATION":
                    actions.append("redact medication (HIPAA compliance)")
                if t == "ACCOUNT_NUMBER":
                    actions.append("mask account number (PCI DSS compliance)")
            return actions

        def weighted_risk_score(counts):
            score = 0
            for t, c in counts.items():
                score += RISK_WEIGHTS.get(t, 15) * c
            return min(100, score)

        counts = {}
        for entity in cleaned:
            counts[entity.type] = counts.get(entity.type, 0) + 1
        summary = {
            "counts": counts,
            "overall_risk_score": weighted_risk_score(counts),
            "compliance_category": "CRITICAL" if any(t in counts for t in ["AADHAAR", "PAN", "MEDICAL_RECORD_NUMBER", "PATIENT_ID", "INSURANCE_NUMBER"]) else ("HIGH" if any(t in counts for t in ["DATE_OF_BIRTH", "MEDICAL_CONDITION", "MEDICATION", "TREATMENT_INFO"]) else ("MEDIUM" if counts else "LOW")),
            "recommended_actions": generate_compliance_actions(counts),
            "total_entities": len(cleaned),
            "hipaa_relevant": any(t in counts for t in ["DATE_OF_BIRTH", "MEDICAL_CONDITION", "MEDICATION", "TREATMENT_INFO", "MEDICAL_RECORD_NUMBER", "PATIENT_ID", "INSURANCE_NUMBER"])
        }

        return AnalyzeResponse(
            document_id=request.document_id,
            entities=cleaned,
            false_positives=fp_cleaned,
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
