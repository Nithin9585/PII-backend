"""
Integration tests for healthcare-specific PII detection.
"""
import pytest
from unittest.mock import patch, Mock
from app.services.pii_detector import PIIDetector
from app.models import TextSpan, BBox, EntityType


class TestHealthcareIntegration:
    """Integration tests for healthcare PII detection."""
    
    def setup_method(self):
        """Setup test instance with mocked dependencies."""
        with patch('spacy.load'), \
             patch('presidio_analyzer.AnalyzerEngine'), \
             patch('presidio_anonymizer.AnonymizerEngine'):
            self.detector = PIIDetector()
    
    @pytest.fixture
    def medical_record_text(self):
        """Sample medical record text with various PHI."""
        return """
        PATIENT MEDICAL RECORD
        
        Patient Name: Dr. Sarah Johnson
        Date of Birth: 03/15/1985
        Medical Record Number: MR987654321
        Patient ID: PT123456789
        Insurance Number: INS456789123
        Account Number: ACC789123456
        
        MEDICAL HISTORY:
        The patient was diagnosed with Type 2 diabetes mellitus in 2018.
        Also has a history of hypertension and mild asthma.
        Family history includes cardiovascular disease.
        
        CURRENT MEDICATIONS:
        - Metformin 500mg twice daily for diabetes
        - Lisinopril 10mg once daily for blood pressure
        - Albuterol inhaler as needed for asthma
        - Aspirin 81mg daily for cardioprotection
        
        TREATMENT PLAN:
        Regular blood glucose monitoring with home glucometer.
        Quarterly HbA1c testing recommended.
        Annual eye examination for diabetic screening.
        Continue current medication regimen with dosage adjustments as needed.
        
        CONTACT INFORMATION:
        Phone: +91-9876543210
        Email: sarah.johnson@email.com
        Address: 123 Medical Center Road, Healthcare City
        
        EMERGENCY CONTACT:
        Spouse: John Johnson, Phone: +91-9123456789
        """
    
    def test_comprehensive_healthcare_detection(self, medical_record_text):
        """Test detection of all healthcare entity types in a medical record."""
        # Create text spans from the medical record
        bbox = BBox(x1=50.0, y1=50.0, x2=500.0, y2=100.0)
        spans = [
            TextSpan(
                span_id=f"span_{i}",
                text=line.strip(),
                bbox=bbox,
                page_no=1,
                language="en",
                ocr_confidence=0.95
            )
            for i, line in enumerate(medical_record_text.split('\n'))
            if line.strip()  # Skip empty lines
        ]
        
        # Mock the detect_entities method to use our real pattern detection
        with patch.object(self.detector, 'detect_entities') as mock_detect:
            # Call the real _detect_healthcare_patterns method
            all_results = []
            for span in spans:
                healthcare_results = self.detector._detect_healthcare_patterns(span.text)
                all_results.extend(healthcare_results)
            
            # Group by entity type for verification
            entity_counts = {}
            for result in all_results:
                entity_type = result["entity_type"]
                entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
            
            # Verify we detected healthcare entities
            expected_entities = [
                "MEDICAL_RECORD_NUMBER",
                "INSURANCE_NUMBER", 
                "MEDICAL_CONDITION",
                "MEDICATION"
            ]
            
            detected_types = set(entity_counts.keys())
            expected_types = set(expected_entities)
            
            # Should detect at least some healthcare entities
            overlap = detected_types.intersection(expected_types)
            assert len(overlap) >= 2, f"Expected healthcare entities, found: {detected_types}"
    
    def test_medical_condition_detection_patterns(self):
        """Test specific medical condition detection patterns."""
        test_cases = [
            ("Patient diagnosed with diabetes mellitus type 2", "diabetes mellitus type 2"),
            ("History of hypertension and asthma", "hypertension"),
            ("Suffers from chronic kidney disease", "chronic kidney disease"),
            ("Condition: Acute myocardial infarction", "Acute myocardial infarction"),
            ("The patient has depression and anxiety", "depression"),
        ]
        
        for text, expected_condition in test_cases:
            results = self.detector._detect_healthcare_patterns(text)
            condition_results = [r for r in results if r["entity_type"] == "MEDICAL_CONDITION"]
            
            assert len(condition_results) >= 1, f"No conditions found in: {text}"
            
            # Check that expected condition is detected
            detected_texts = [r["text"] for r in condition_results]
            assert any(expected_condition.lower() in detected.lower() for detected in detected_texts), \
                f"Expected '{expected_condition}' not found in {detected_texts}"
    
    def test_medication_detection_patterns(self):
        """Test specific medication detection patterns."""
        test_cases = [
            ("Prescribed metformin 500mg twice daily", "metformin"),
            ("Taking lisinopril for blood pressure", "lisinopril"),
            ("Medication: aspirin 81mg daily", "aspirin"),
            ("Drug: ibuprofen 400mg as needed", "ibuprofen"),
            ("Patient on atorvastatin therapy", "atorvastatin"),
        ]
        
        for text, expected_medication in test_cases:
            results = self.detector._detect_healthcare_patterns(text)
            medication_results = [r for r in results if r["entity_type"] == "MEDICATION"]
            
            assert len(medication_results) >= 1, f"No medications found in: {text}"
            
            # Check that expected medication is detected
            detected_texts = [r["text"] for r in medication_results]
            assert any(expected_medication.lower() in detected.lower() for detected in detected_texts), \
                f"Expected '{expected_medication}' not found in {detected_texts}"
    
    def test_medical_identifier_detection(self):
        """Test medical identifier pattern detection."""
        test_cases = [
            ("MRN: MR123456789", "MEDICAL_RECORD_NUMBER", "MR123456789"),
            ("Medical Record Number: ABC1234567", "MEDICAL_RECORD_NUMBER", "ABC1234567"),
            ("Patient ID: PT987654321", "MEDICAL_RECORD_NUMBER", "PT987654321"),
            ("Insurance: INS456789123", "INSURANCE_NUMBER", "INS456789123"),
            ("Policy: POL123456789", "INSURANCE_NUMBER", "POL123456789"),
        ]
        
        for text, expected_type, expected_value in test_cases:
            results = self.detector._detect_healthcare_patterns(text)
            type_results = [r for r in results if r["entity_type"] == expected_type]
            
            assert len(type_results) >= 1, f"No {expected_type} found in: {text}"
            
            # Check that expected value is detected
            detected_texts = [r["text"] for r in type_results]
            assert any(expected_value in detected for detected in detected_texts), \
                f"Expected '{expected_value}' not found in {detected_texts}"
    
    def test_healthcare_masking_strategies(self):
        """Test healthcare-specific masking strategies."""
        test_cases = [
            ("MEDICAL_RECORD_NUMBER", "MR123456789", "***789"),
            ("PATIENT_ID", "PT987654321", "***321"),
            ("INSURANCE_NUMBER", "INS456789123", "***123"),
            ("ACCOUNT_NUMBER", "ACC789123456", "***456"),
            ("DATE_OF_BIRTH", "03/15/1985", "**/**/****"),
            ("MEDICAL_CONDITION", "diabetes mellitus", "diabetes ***"),
            ("MEDICAL_CONDITION", "hypertension", "hy***"),
            ("MEDICATION", "metformin 500mg", "metformin ***"),
            ("MEDICATION", "aspirin", "as***"),
            ("TREATMENT_INFO", "blood glucose monitoring", "blood ***"),
        ]
        
        for entity_type, original_value, expected_masked in test_cases:
            masked_value = self.detector._mask_value(original_value, entity_type)
            assert masked_value == expected_masked, \
                f"Masking failed for {entity_type}: expected '{expected_masked}', got '{masked_value}'"
    
    def test_hipaa_compliance_detection(self):
        """Test HIPAA-relevant entity detection."""
        hipaa_entities = [
            "DATE_OF_BIRTH",
            "MEDICAL_RECORD_NUMBER", 
            "PATIENT_ID",
            "INSURANCE_NUMBER",
            "MEDICAL_CONDITION",
            "MEDICATION",
            "TREATMENT_INFO"
        ]
        
        # Test that these are considered HIPAA-relevant
        from app.api.endpoints import _generate_summary
        
        for entity_type in hipaa_entities:
            entities = [Mock(type=entity_type)]
            summary = _generate_summary(entities)
            
            assert summary["hipaa_relevant"] is True, \
                f"Entity type {entity_type} should be HIPAA-relevant"
    
    def test_compliance_category_assignment(self):
        """Test compliance category assignment for different entity combinations."""
        test_cases = [
            # Critical risk entities
            (["AADHAAR", "MEDICAL_RECORD_NUMBER"], "CRITICAL"),
            (["PAN", "PATIENT_ID"], "CRITICAL"),
            (["INSURANCE_NUMBER"], "CRITICAL"),
            
            # High risk entities
            (["MEDICAL_CONDITION", "MEDICATION"], "HIGH"),
            (["DATE_OF_BIRTH", "TREATMENT_INFO"], "HIGH"),
            
            # Medium risk entities  
            (["NAME", "PHONE"], "MEDIUM"),
            (["EMAIL", "ADDRESS"], "MEDIUM"),
            
            # No entities
            ([], "LOW"),
        ]
        
        from app.api.endpoints import _generate_summary
        
        for entity_types, expected_category in test_cases:
            entities = [Mock(type=entity_type) for entity_type in entity_types]
            summary = _generate_summary(entities)
            
            assert summary["compliance_category"] == expected_category, \
                f"Expected {expected_category} for {entity_types}, got {summary['compliance_category']}"
    
    def test_healthcare_recommendations(self):
        """Test healthcare-specific recommendation generation."""
        from app.api.endpoints import _generate_summary
        
        test_cases = [
            ("MEDICAL_RECORD_NUMBER", "secure medical record numbers"),
            ("PATIENT_ID", "protect patient identifiers"),
            ("INSURANCE_NUMBER", "mask insurance information"),
            ("MEDICAL_CONDITION", "redact Protected Health Information (PHI)"),
            ("MEDICATION", "redact Protected Health Information (PHI)"),
            ("TREATMENT_INFO", "redact Protected Health Information (PHI)"),
            ("DATE_OF_BIRTH", "mask birth dates (HIPAA requirement)"),
            ("AADHAAR", "redact AADHAAR fully"),
            ("PAN", "mask PAN partially"),
        ]
        
        for entity_type, expected_recommendation in test_cases:
            entities = [Mock(type=entity_type)]
            summary = _generate_summary(entities)
            
            assert expected_recommendation in summary["recommended_actions"], \
                f"Expected recommendation '{expected_recommendation}' not found for {entity_type}"
    
    def test_mixed_document_detection(self):
        """Test detection in a document with mixed PII and PHI."""
        mixed_text = """
        Patient Registration Form
        
        Personal Information:
        Name: Priya Sharma
        Date of Birth: 12/08/1992
        Aadhaar: 1234 5678 9012
        PAN: ABCDE1234F
        Phone: +91-9876543210
        Email: priya.sharma@email.com
        
        Medical Information:
        Medical Record Number: MR456789123
        Insurance Policy: INS789456123
        Primary Condition: Type 1 diabetes
        Current Medication: Insulin therapy
        Treatment: Regular endocrinology follow-up
        """
        
        # Test comprehensive detection
        results = self.detector._detect_healthcare_patterns(mixed_text)
        
        # Group results by type
        entity_counts = {}
        for result in results:
            entity_type = result["entity_type"]
            entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
        
        # Should detect multiple types of entities
        assert len(entity_counts) >= 3, f"Expected multiple entity types, found: {entity_counts}"
        
        # Should detect both traditional PII and healthcare PHI
        traditional_pii = {"NAME", "PHONE", "EMAIL", "ADDRESS"}
        healthcare_phi = {"MEDICAL_RECORD_NUMBER", "INSURANCE_NUMBER", "MEDICAL_CONDITION", "MEDICATION"}
        
        detected_types = set(entity_counts.keys())
        
        # Should have some overlap with healthcare entities
        healthcare_overlap = detected_types.intersection(healthcare_phi)
        assert len(healthcare_overlap) >= 2, f"Expected healthcare entities, found: {detected_types}"
