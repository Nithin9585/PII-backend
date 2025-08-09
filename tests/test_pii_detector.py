"""
Unit tests for PII detector service.
"""
import pytest
from unittest.mock import Mock, patch
from app.services.pii_detector import PIIDetector
from app.models import TextSpan, BBox, EntityType


class TestPIIDetector:
    """Test PIIDetector class."""
    
    def setup_method(self):
        """Setup test instance."""
        # Mock spaCy and Presidio to avoid loading heavy models in tests
        with patch('spacy.load'), \
             patch('presidio_analyzer.AnalyzerEngine'), \
             patch('presidio_anonymizer.AnonymizerEngine'):
            self.detector = PIIDetector()
    
    def test_is_medical_number(self):
        """Test medical number detection heuristic."""
        # Valid medical numbers
        assert self.detector._is_medical_number("MR123456789")
        assert self.detector._is_medical_number("PT987654321")
        assert self.detector._is_medical_number("ABC123DEF456")
        
        # Invalid medical numbers
        assert not self.detector._is_medical_number("12345")  # Too short
        assert not self.detector._is_medical_number("123456789012345678")  # Too long
        assert not self.detector._is_medical_number("hello world")  # Not alphanumeric pattern
        assert not self.detector._is_medical_number("")  # Empty string
    
    def test_detect_healthcare_patterns_mrn(self):
        """Test medical record number pattern detection."""
        text = "Patient MRN: MR123456789 was admitted today"
        results = self.detector._detect_healthcare_patterns(text)
        
        mrn_results = [r for r in results if r["entity_type"] == "MEDICAL_RECORD_NUMBER"]
        assert len(mrn_results) >= 1
        assert any("MR123456789" in r["text"] for r in mrn_results)
    
    def test_detect_healthcare_patterns_insurance(self):
        """Test insurance number pattern detection."""
        text = "Insurance: INS987654321 covers the procedure"
        results = self.detector._detect_healthcare_patterns(text)
        
        insurance_results = [r for r in results if r["entity_type"] == "INSURANCE_NUMBER"]
        assert len(insurance_results) >= 1
        assert any("INS987654321" in r["text"] for r in insurance_results)
    
    def test_detect_healthcare_patterns_conditions(self):
        """Test medical condition pattern detection."""
        test_cases = [
            "Patient diagnosed with diabetes mellitus type 2",
            "History of hypertension and asthma",
            "Suffers from chronic arthritis",
            "Patient has diabetes"
        ]
        
        for text in test_cases:
            results = self.detector._detect_healthcare_patterns(text)
            condition_results = [r for r in results if r["entity_type"] == "MEDICAL_CONDITION"]
            assert len(condition_results) >= 1, f"No conditions found in: {text}"
    
    def test_detect_healthcare_patterns_medications(self):
        """Test medication pattern detection."""
        test_cases = [
            "Prescribed metformin 500mg twice daily",
            "Taking lisinopril for blood pressure",
            "Patient on aspirin therapy",
            "Medication: ibuprofen 400mg"
        ]
        
        for text in test_cases:
            results = self.detector._detect_healthcare_patterns(text)
            medication_results = [r for r in results if r["entity_type"] == "MEDICATION"]
            assert len(medication_results) >= 1, f"No medications found in: {text}"
    
    def test_mask_value_aadhaar(self):
        """Test Aadhaar masking."""
        assert self.detector._mask_value("123456789012", "AADHAAR") == "***-***-9012"
        assert self.detector._mask_value("1234", "AADHAAR") == "***-***-1234"
        assert self.detector._mask_value("123", "AADHAAR") == "***"
    
    def test_mask_value_pan(self):
        """Test PAN masking."""
        assert self.detector._mask_value("ABCDE1234F", "PAN") == "*****34F"
        assert self.detector._mask_value("AB", "PAN") == "*****AB"
        assert self.detector._mask_value("A", "PAN") == "***"
    
    def test_mask_value_phone(self):
        """Test phone number masking."""
        assert self.detector._mask_value("9876543210", "PHONE") == "******3210"
        assert self.detector._mask_value("1234", "PHONE") == "******1234"
        assert self.detector._mask_value("123", "PHONE") == "***"
    
    def test_mask_value_medical_identifiers(self):
        """Test masking of medical identifiers."""
        test_cases = [
            ("MEDICAL_RECORD_NUMBER", "MR123456789", "***789"),
            ("PATIENT_ID", "PT987654321", "***321"),
            ("INSURANCE_NUMBER", "INS123456789", "***789"),
            ("ACCOUNT_NUMBER", "ACC987654321", "***321")
        ]
        
        for entity_type, value, expected in test_cases:
            result = self.detector._mask_value(value, entity_type)
            assert result == expected, f"Failed for {entity_type}: expected {expected}, got {result}"
    
    def test_mask_value_date_of_birth(self):
        """Test date of birth masking."""
        assert self.detector._mask_value("01/15/1980", "DATE_OF_BIRTH") == "**/**/****"
        assert self.detector._mask_value("1980-01-15", "DATE_OF_BIRTH") == "***"  # No slash format
        assert self.detector._mask_value("Jan 15 1980", "DATE_OF_BIRTH") == "***"
    
    def test_mask_value_medical_info(self):
        """Test masking of medical information."""
        test_cases = [
            ("MEDICAL_CONDITION", "diabetes mellitus", "diabetes ***"),
            ("MEDICAL_CONDITION", "hypertension", "hy***"),  # Single word, short
            ("MEDICATION", "metformin 500mg", "metformin ***"),
            ("MEDICATION", "aspirin", "as***"),
            ("TREATMENT_INFO", "blood glucose monitoring", "blood ***"),
            ("TREATMENT_INFO", "surgery", "su***")
        ]
        
        for entity_type, value, expected in test_cases:
            result = self.detector._mask_value(value, entity_type)
            assert result == expected, f"Failed for {entity_type}: expected {expected}, got {result}"
    
    def test_mask_value_default(self):
        """Test default masking behavior."""
        result = self.detector._mask_value("some random text", "UNKNOWN_TYPE")
        assert result == "som**********"  # Limited to 10 stars for readability
        
        result = self.detector._mask_value("hi", "UNKNOWN_TYPE")
        assert result == "hi"  # Too short to mask beyond 3 chars
        
        result = self.detector._mask_value("test", "UNKNOWN_TYPE")
        assert result == "tes*"  # Single star for 4-char string
    
    @patch('spacy.load')
    def test_run_spacy_ner_mapping(self, mock_spacy_load):
        """Test spaCy NER entity mapping."""
        # Mock spaCy doc and entities
        mock_ent = Mock()
        mock_ent.label_ = "PERSON"
        mock_ent.start_char = 0
        mock_ent.end_char = 4
        mock_ent.text = "John"
        
        mock_doc = Mock()
        mock_doc.ents = [mock_ent]
        
        mock_nlp = Mock()
        mock_nlp.return_value = mock_doc
        mock_spacy_load.return_value = mock_nlp
        
        # Recreate detector with mocked spaCy
        with patch('presidio_analyzer.AnalyzerEngine'), \
             patch('presidio_anonymizer.AnonymizerEngine'):
            detector = PIIDetector()
            detector.nlp = mock_nlp
        
        results = detector._run_spacy_ner("John Smith")
        
        # Should map PERSON to NAME
        name_results = [r for r in results if r["entity_type"] == "NAME"]
        assert len(name_results) == 1
        assert name_results[0]["text"] == "John"
    
    def test_run_spacy_ner_date_mapping(self):
        """Test DATE entity mapping to DATE_OF_BIRTH."""
        # Mock spaCy for DATE entity
        mock_ent = Mock()
        mock_ent.label_ = "DATE"
        mock_ent.start_char = 5
        mock_ent.end_char = 15
        mock_ent.text = "01/15/1980"
        
        mock_doc = Mock()
        mock_doc.ents = [mock_ent]
        
        mock_nlp = Mock()
        mock_nlp.return_value = mock_doc
        
        with patch('presidio_analyzer.AnalyzerEngine'), \
             patch('presidio_anonymizer.AnonymizerEngine'):
            detector = PIIDetector()
            detector.nlp = mock_nlp
        
        results = detector._run_spacy_ner("DOB: 01/15/1980")
        
        # Should have both spaCy result and healthcare patterns
        date_results = [r for r in results if r["entity_type"] == "DATE_OF_BIRTH"]
        assert len(date_results) >= 1
    
    def test_comprehensive_healthcare_detection(self):
        """Test comprehensive healthcare text detection."""
        healthcare_text = """
        Patient: John Smith, DOB: 01/15/1980
        MRN: MR123456789, Insurance: INS987654321
        Diagnosed with diabetes mellitus and hypertension
        Prescribed metformin 500mg and lisinopril 10mg
        Treatment plan includes blood glucose monitoring
        """
        
        results = self.detector._detect_healthcare_patterns(healthcare_text)
        
        # Check that we detect various entity types
        entity_types = {r["entity_type"] for r in results}
        
        expected_types = {
            "MEDICAL_RECORD_NUMBER",
            "INSURANCE_NUMBER", 
            "MEDICAL_CONDITION",
            "MEDICATION"
        }
        
        # Should detect at least some of these types
        assert len(entity_types.intersection(expected_types)) >= 2
    
    def test_edge_cases(self):
        """Test edge cases and error handling."""
        # Empty text
        results = self.detector._detect_healthcare_patterns("")
        assert results == []
        
        # Text with no patterns
        results = self.detector._detect_healthcare_patterns("This is just normal text with no PII.")
        assert results == []
        
        # Very short text
        results = self.detector._detect_healthcare_patterns("Hi")
        assert results == []
        
        # Test masking edge cases
        assert self.detector._mask_value("", "AADHAAR") == "***"
        assert self.detector._mask_value("A", "MEDICAL_CONDITION") == "***"
