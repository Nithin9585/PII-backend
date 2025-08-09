"""
Unit tests for Pydantic models.
"""
import pytest
from pydantic import ValidationError
from app.models import (
    EntityType,
    BBox,
    TextSpan,
    Page,
    AnalyzeRequest,
    DetectedEntity,
    AnalyzeResponse
)


class TestEntityType:
    """Test EntityType enum."""
    
    def test_all_entity_types_exist(self):
        """Test that all expected entity types are defined."""
        expected_types = [
            "AADHAAR", "PAN", "PHONE", "EMAIL", "NAME", "ADDRESS",
            "AGE", "SEX", "GENDER", "DATE_OF_BIRTH",
            "MEDICAL_RECORD_NUMBER", "PATIENT_ID", "INSURANCE_NUMBER",
            "ACCOUNT_NUMBER", "MEDICAL_CONDITION", "MEDICATION",
            "TREATMENT_INFO", "SIGNATURE"
        ]
        
        for entity_type in expected_types:
            assert hasattr(EntityType, entity_type)
            assert EntityType[entity_type].value == entity_type
    
    def test_entity_type_string_values(self):
        """Test that EntityType values are strings."""
        assert EntityType.AADHAAR == "AADHAAR"
        assert EntityType.MEDICAL_CONDITION == "MEDICAL_CONDITION"
        assert EntityType.MEDICATION == "MEDICATION"


class TestBBox:
    """Test BBox model."""
    
    def test_valid_bbox_creation(self):
        """Test creating a valid bounding box."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        assert bbox.x1 == 10.0
        assert bbox.y1 == 20.0
        assert bbox.x2 == 100.0
        assert bbox.y2 == 200.0
    
    def test_bbox_with_integers(self):
        """Test that integers are converted to floats."""
        bbox = BBox(x1=10, y1=20, x2=100, y2=200)
        assert isinstance(bbox.x1, float)
        assert isinstance(bbox.y1, float)
    
    def test_invalid_bbox_missing_fields(self):
        """Test that missing required fields raise validation error."""
        with pytest.raises(ValidationError):
            BBox(x1=10.0, y1=20.0, x2=100.0)  # Missing y2


class TestTextSpan:
    """Test TextSpan model."""
    
    def test_valid_text_span_creation(self):
        """Test creating a valid text span."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.95
        )
        
        assert span.span_id == "test_span"
        assert span.text == "Sample text"
        assert span.bbox == bbox
        assert span.page_no == 1
        assert span.language == "en"
        assert span.ocr_confidence == 0.95
    
    def test_text_span_default_values(self):
        """Test default values for optional fields."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1
        )
        
        assert span.language == "en"  # Default value
        assert span.ocr_confidence == 1.0  # Default value
    
    def test_invalid_ocr_confidence(self):
        """Test that invalid OCR confidence values are handled."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        # OCR confidence should be between 0 and 1
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1,
            ocr_confidence=1.5  # This should still work with Pydantic
        )
        assert span.ocr_confidence == 1.5


class TestPage:
    """Test Page model."""
    
    def test_valid_page_creation(self):
        """Test creating a valid page."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1
        )
        
        page = Page(
            page_no=1,
            page_size={"width": 595, "height": 842},
            spans=[span]
        )
        
        assert page.page_no == 1
        assert page.page_size == {"width": 595, "height": 842}
        assert len(page.spans) == 1
        assert page.spans[0] == span
    
    def test_empty_spans_list(self):
        """Test page with empty spans list."""
        page = Page(
            page_no=1,
            page_size={"width": 595, "height": 842},
            spans=[]
        )
        
        assert len(page.spans) == 0


class TestAnalyzeRequest:
    """Test AnalyzeRequest model."""
    
    def test_valid_analyze_request(self):
        """Test creating a valid analyze request."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1
        )
        page = Page(
            page_no=1,
            page_size={"width": 595, "height": 842},
            spans=[span]
        )
        
        request = AnalyzeRequest(
            document_id="test_doc",
            file_type="pdf",
            pages=[page]
        )
        
        assert request.document_id == "test_doc"
        assert request.file_type == "pdf"
        assert len(request.pages) == 1
    
    def test_default_options(self):
        """Test that default options are set correctly."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1
        )
        page = Page(
            page_no=1,
            page_size={"width": 595, "height": 842},
            spans=[span]
        )
        
        request = AnalyzeRequest(
            document_id="test_doc",
            pages=[page]
        )
        
        # Check default values
        assert request.file_type == "pdf"
        assert "entities_to_detect" in request.options
        assert "use_llm_validation" in request.options
        assert "languages" in request.options
        
        # Check that all healthcare entities are included by default
        expected_entities = [
            "AADHAAR", "PAN", "PHONE", "EMAIL", "NAME", "ADDRESS",
            "AGE", "SEX", "GENDER", "DATE_OF_BIRTH",
            "MEDICAL_RECORD_NUMBER", "PATIENT_ID", "INSURANCE_NUMBER",
            "ACCOUNT_NUMBER", "MEDICAL_CONDITION", "MEDICATION",
            "TREATMENT_INFO"
        ]
        
        for entity in expected_entities:
            assert entity in request.options["entities_to_detect"]
    
    def test_custom_options(self):
        """Test analyze request with custom options."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        span = TextSpan(
            span_id="test_span",
            text="Sample text",
            bbox=bbox,
            page_no=1
        )
        page = Page(
            page_no=1,
            page_size={"width": 595, "height": 842},
            spans=[span]
        )
        
        custom_options = {
            "entities_to_detect": ["NAME", "EMAIL"],
            "use_llm_validation": True,
            "languages": ["en"]
        }
        
        request = AnalyzeRequest(
            document_id="test_doc",
            pages=[page],
            options=custom_options
        )
        
        assert request.options["entities_to_detect"] == ["NAME", "EMAIL"]
        assert request.options["use_llm_validation"] is True


class TestDetectedEntity:
    """Test DetectedEntity model."""
    
    def test_valid_detected_entity(self):
        """Test creating a valid detected entity."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        entity = DetectedEntity(
            type=EntityType.NAME,
            value="John ***",
            confidence=0.95,
            method="ner",
            page_no=1,
            bbox=bbox,
            source_span_ids=["span_1"],
            language="en"
        )
        
        assert entity.type == EntityType.NAME
        assert entity.value == "John ***"
        assert entity.confidence == 0.95
        assert entity.method == "ner"
        assert entity.page_no == 1
        assert entity.bbox == bbox
        assert entity.source_span_ids == ["span_1"]
        assert entity.language == "en"
        assert entity.validations == {}  # Default value
    
    def test_healthcare_entity_types(self):
        """Test creating entities with healthcare types."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        # Test medical condition
        medical_entity = DetectedEntity(
            type=EntityType.MEDICAL_CONDITION,
            value="diabetes ***",
            confidence=0.88,
            method="rule",
            page_no=1,
            bbox=bbox,
            source_span_ids=["medical_span"],
            language="en"
        )
        
        assert medical_entity.type == EntityType.MEDICAL_CONDITION
        assert medical_entity.value == "diabetes ***"
        
        # Test medication
        medication_entity = DetectedEntity(
            type=EntityType.MEDICATION,
            value="metformin ***",
            confidence=0.92,
            method="rule",
            page_no=1,
            bbox=bbox,
            source_span_ids=["med_span"],
            language="en"
        )
        
        assert medication_entity.type == EntityType.MEDICATION
        assert medication_entity.value == "metformin ***"
    
    def test_custom_validations(self):
        """Test entity with custom validations."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        entity = DetectedEntity(
            type=EntityType.AADHAAR,
            value="***-***-9012",
            confidence=0.99,
            method="rule",
            page_no=1,
            bbox=bbox,
            source_span_ids=["aadhaar_span"],
            language="en",
            validations={
                "regex_match": True,
                "context_score": 0.95,
                "luhn_check": True
            }
        )
        
        assert entity.validations["regex_match"] is True
        assert entity.validations["context_score"] == 0.95
        assert entity.validations["luhn_check"] is True


class TestAnalyzeResponse:
    """Test AnalyzeResponse model."""
    
    def test_valid_analyze_response(self):
        """Test creating a valid analyze response."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        entity = DetectedEntity(
            type=EntityType.NAME,
            value="John ***",
            confidence=0.95,
            method="ner",
            page_no=1,
            bbox=bbox,
            source_span_ids=["span_1"],
            language="en"
        )
        
        summary = {
            "counts": {"NAME": 1},
            "overall_risk_score": 50,
            "compliance_category": "MEDIUM",
            "recommended_actions": ["mask names"],
            "total_entities": 1,
            "hipaa_relevant": False
        }
        
        response = AnalyzeResponse(
            document_id="test_doc",
            entities=[entity],
            summary=summary
        )
        
        assert response.document_id == "test_doc"
        assert len(response.entities) == 1
        assert response.entities[0] == entity
        assert response.summary == summary
        assert response.warnings == []  # Default value
    
    def test_response_with_warnings(self):
        """Test analyze response with warnings."""
        bbox = BBox(x1=10.0, y1=20.0, x2=100.0, y2=200.0)
        
        entity = DetectedEntity(
            type=EntityType.MEDICAL_CONDITION,
            value="diabetes ***",
            confidence=0.85,
            method="rule",
            page_no=1,
            bbox=bbox,
            source_span_ids=["medical_span"],
            language="en"
        )
        
        summary = {
            "counts": {"MEDICAL_CONDITION": 1},
            "overall_risk_score": 80,
            "compliance_category": "HIGH",
            "recommended_actions": ["redact Protected Health Information (PHI)"],
            "total_entities": 1,
            "hipaa_relevant": True
        }
        
        warnings = ["LLM validation requested but unavailable: set GEMINI_API_KEY"]
        
        response = AnalyzeResponse(
            document_id="medical_doc",
            entities=[entity],
            summary=summary,
            warnings=warnings
        )
        
        assert response.warnings == warnings
        assert response.summary["hipaa_relevant"] is True
        assert response.summary["compliance_category"] == "HIGH"
