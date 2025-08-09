"""
Integration tests for API endpoints.
"""
import pytest
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from app.main import app
from app.models import DetectedEntity, EntityType, BBox


client = TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_success(self):
        """Test successful health check."""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "pii-detection"
    
    def test_health_check_method_not_allowed(self):
        """Test that POST is not allowed on health endpoint."""
        response = client.post("/api/v1/health")
        assert response.status_code == 405


class TestRootEndpoint:
    """Test root endpoint."""
    
    def test_root_endpoint(self):
        """Test root endpoint returns basic info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "PII Detection Service"
        assert data["version"] == "1.0.0"
        assert data["docs"] == "/docs"


class TestAnalyzeEndpoint:
    """Test analyze endpoint."""
    
    def test_analyze_basic_request(self, sample_analyze_request):
        """Test basic analyze request."""
        with patch('app.api.endpoints.pii_detector', None), \
             patch('app.services.pii_detector.PIIDetector') as mock_detector_class:
            # Mock the detector instance and its methods
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            
            # Mock detected entities
            mock_entity = DetectedEntity(
                type=EntityType.AADHAAR,
                value="***-***-9012",
                confidence=0.95,
                method="rule",
                page_no=1,
                bbox=BBox(x1=100.0, y1=100.0, x2=200.0, y2=120.0),
                source_span_ids=["span_1"],
                language="en",
                validations={"regex_match": True}
            )
            
            mock_detector.detect_entities.return_value = [mock_entity]
            
            response = client.post(
                "/api/v1/analyze",
                json=sample_analyze_request.model_dump()
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Check response structure
            assert "document_id" in data
            assert "entities" in data
            assert "summary" in data
            assert "warnings" in data
            
            # Check entity data
            assert len(data["entities"]) == 1
            entity = data["entities"][0]
            assert entity["type"] == "AADHAAR"
            assert entity["value"] == "***-***-9012"
            assert entity["confidence"] == 0.95
            assert entity["method"] == "rule"
            
            # Check summary
            assert "counts" in data["summary"]
            assert "overall_risk_score" in data["summary"]
            assert "compliance_category" in data["summary"]
            assert "recommended_actions" in data["summary"]
    
    def test_analyze_healthcare_request(self, healthcare_analyze_request):
        """Test healthcare-specific analyze request."""
        with patch('app.api.endpoints.pii_detector', None), \
             patch('app.services.pii_detector.PIIDetector') as mock_detector_class:
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            
            # Mock healthcare entities
            healthcare_entities = [
                DetectedEntity(
                    type=EntityType.NAME,
                    value="John ***",
                    confidence=0.85,
                    method="ner",
                    page_no=1,
                    bbox=BBox(x1=50.0, y1=100.0, x2=400.0, y2=120.0),
                    source_span_ids=["span_medical"],
                    language="en"
                ),
                DetectedEntity(
                    type=EntityType.MEDICAL_RECORD_NUMBER,
                    value="***6789",
                    confidence=0.95,
                    method="rule",
                    page_no=1,
                    bbox=BBox(x1=50.0, y1=100.0, x2=400.0, y2=120.0),
                    source_span_ids=["span_medical"],
                    language="en"
                ),
                DetectedEntity(
                    type=EntityType.MEDICAL_CONDITION,
                    value="diabetes ***",
                    confidence=0.88,
                    method="rule",
                    page_no=1,
                    bbox=BBox(x1=50.0, y1=100.0, x2=400.0, y2=120.0),
                    source_span_ids=["span_medical"],
                    language="en"
                ),
                DetectedEntity(
                    type=EntityType.MEDICATION,
                    value="metformin ***",
                    confidence=0.92,
                    method="rule",
                    page_no=1,
                    bbox=BBox(x1=50.0, y1=100.0, x2=400.0, y2=120.0),
                    source_span_ids=["span_medical"],
                    language="en"
                )
            ]
            
            mock_detector.detect_entities.return_value = healthcare_entities
            
            response = client.post(
                "/api/v1/analyze",
                json=healthcare_analyze_request.model_dump()
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Check healthcare-specific response
            assert len(data["entities"]) == 4
            
            # Check entity types
            entity_types = {entity["type"] for entity in data["entities"]}
            expected_types = {"NAME", "MEDICAL_RECORD_NUMBER", "MEDICAL_CONDITION", "MEDICATION"}
            assert entity_types == expected_types
            
            # Check healthcare-specific summary fields
            summary = data["summary"]
            assert "hipaa_relevant" in summary
            assert summary["hipaa_relevant"] is True
            assert summary["compliance_category"] in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
            
            # Check healthcare recommendations
            actions = summary["recommended_actions"]
            healthcare_actions = [
                "secure medical record numbers",
                "redact Protected Health Information (PHI)"
            ]
            assert any(action in actions for action in healthcare_actions)
    
    def test_analyze_with_llm_validation(self, sample_analyze_request):
        """Test analyze request with LLM validation enabled."""
        # Modify request to enable LLM validation
        request_data = sample_analyze_request.model_dump()
        request_data["options"]["use_llm_validation"] = True
        
        with patch('app.services.pii_detector.PIIDetector') as mock_detector_class, \
             patch('app.services.llm_validator.LLMValidator') as mock_validator_class:
            
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            
            mock_validator = Mock()
            mock_validator_class.return_value = mock_validator
            
            # Mock entities before and after validation
            original_entity = DetectedEntity(
                type=EntityType.NAME,
                value="John ***",
                confidence=0.85,
                method="ner",
                page_no=1,
                bbox=BBox(x1=100.0, y1=100.0, x2=200.0, y2=120.0),
                source_span_ids=["span_1"],
                language="en"
            )
            
            validated_entity = DetectedEntity(
                type=EntityType.NAME,
                value="John ***",
                confidence=0.95,  # Higher confidence after validation
                method="llm",
                page_no=1,
                bbox=BBox(x1=100.0, y1=100.0, x2=200.0, y2=120.0),
                source_span_ids=["span_1"],
                language="en",
                validations={"llm_validated": True}
            )
            
            mock_detector.detect_entities.return_value = [original_entity]
            mock_validator.validate_entities.return_value = [validated_entity]
            
            # Mock environment variable for API key
            with patch('app.api.endpoints._gemini_api_key', 'test_api_key'):
                response = client.post(
                    "/api/v1/analyze",
                    json=request_data
                )
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify LLM validation was called
            mock_validator.validate_entities.assert_called_once()
            
            # Check that entity shows LLM validation
            entity = data["entities"][0]
            assert entity["method"] == "llm"
            assert entity["confidence"] == 0.95
    
    def test_analyze_llm_validation_no_api_key(self, sample_analyze_request):
        """Test LLM validation request without API key."""
        request_data = sample_analyze_request.model_dump()
        request_data["options"]["use_llm_validation"] = True
        
        with patch('app.services.pii_detector.PIIDetector') as mock_detector_class, \
             patch('app.api.endpoints._gemini_api_key', ''):  # No API key
            
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            
            mock_entity = DetectedEntity(
                type=EntityType.NAME,
                value="John ***",
                confidence=0.85,
                method="ner",
                page_no=1,
                bbox=BBox(x1=100.0, y1=100.0, x2=200.0, y2=120.0),
                source_span_ids=["span_1"],
                language="en"
            )
            
            mock_detector.detect_entities.return_value = [mock_entity]
            
            response = client.post(
                "/api/v1/analyze",
                json=request_data
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Should have warning about missing API key
            assert len(data["warnings"]) == 1
            assert "GEMINI_API_KEY" in data["warnings"][0]
    
    def test_analyze_invalid_request(self):
        """Test analyze endpoint with invalid request data."""
        invalid_request = {
            "document_id": "test",
            # Missing required fields
        }
        
        response = client.post(
            "/api/v1/analyze",
            json=invalid_request
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_analyze_empty_pages(self):
        """Test analyze with empty pages list."""
        request_data = {
            "document_id": "empty_doc",
            "file_type": "pdf",
            "pages": []
        }
        
        with patch('app.services.pii_detector.PIIDetector') as mock_detector_class:
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            mock_detector.detect_entities.return_value = []
            
            response = client.post(
                "/api/v1/analyze",
                json=request_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["entities"]) == 0
    
    def test_analyze_server_error(self, sample_analyze_request):
        """Test analyze endpoint when service throws exception."""
        with patch('app.services.pii_detector.PIIDetector') as mock_detector_class:
            mock_detector = Mock()
            mock_detector_class.return_value = mock_detector
            mock_detector.detect_entities.side_effect = Exception("Service error")
            
            response = client.post(
                "/api/v1/analyze",
                json=sample_analyze_request.model_dump()
            )
            
            assert response.status_code == 500
            data = response.json()
            assert "Analysis failed" in data["detail"]


class TestSummaryGeneration:
    """Test summary generation logic."""
    
    def test_generate_summary_basic(self):
        """Test basic summary generation."""
        from app.api.endpoints import _generate_summary
        
        # Mock entities
        entities = [
            Mock(type="NAME"),
            Mock(type="EMAIL"),
            Mock(type="AADHAAR")
        ]
        
        summary = _generate_summary(entities)
        
        assert summary["counts"]["NAME"] == 1
        assert summary["counts"]["EMAIL"] == 1
        assert summary["counts"]["AADHAAR"] == 1
        assert summary["total_entities"] == 3
        assert "overall_risk_score" in summary
        assert "compliance_category" in summary
        assert "recommended_actions" in summary
    
    def test_generate_summary_healthcare_high_risk(self):
        """Test summary for high-risk healthcare entities."""
        from app.api.endpoints import _generate_summary
        
        entities = [
            Mock(type="MEDICAL_RECORD_NUMBER"),
            Mock(type="MEDICAL_CONDITION"),
            Mock(type="MEDICATION"),
            Mock(type="DATE_OF_BIRTH")
        ]
        
        summary = _generate_summary(entities)
        
        assert summary["compliance_category"] == "CRITICAL"
        assert summary["hipaa_relevant"] is True
        
        # Check healthcare-specific recommendations
        actions = summary["recommended_actions"]
        expected_actions = [
            "secure medical record numbers",
            "redact Protected Health Information (PHI)",
            "mask birth dates (HIPAA requirement)"
        ]
        
        for action in expected_actions:
            assert action in actions
    
    def test_generate_summary_no_entities(self):
        """Test summary generation with no entities."""
        from app.api.endpoints import _generate_summary
        
        summary = _generate_summary([])
        
        assert summary["counts"] == {}
        assert summary["total_entities"] == 0
        assert summary["overall_risk_score"] == 0
        assert summary["compliance_category"] == "LOW"
        assert summary["recommended_actions"] == []
        assert summary["hipaa_relevant"] is False
    
    def test_generate_summary_mixed_entities(self):
        """Test summary with mixed PII and PHI entities."""
        from app.api.endpoints import _generate_summary
        
        entities = [
            Mock(type="NAME"),           # Low risk
            Mock(type="PHONE"),          # Low risk  
            Mock(type="AADHAAR"),        # High risk
            Mock(type="MEDICAL_CONDITION"),  # Medium risk
            Mock(type="INSURANCE_NUMBER")    # High risk
        ]
        
        summary = _generate_summary(entities)
        
        # Should be critical due to high-risk entities
        assert summary["compliance_category"] == "CRITICAL"
        assert summary["hipaa_relevant"] is True
        
        # Risk score should reflect mixed entity types
        assert summary["overall_risk_score"] > 50
        
        # Should have recommendations for different entity types
        actions = summary["recommended_actions"]
        assert "redact AADHAAR fully" in actions
        assert "redact Protected Health Information (PHI)" in actions
        assert "mask insurance information" in actions
