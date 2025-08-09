"""
Test configuration and fixtures for PII Detection Service tests.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models import TextSpan, BBox, Page, AnalyzeRequest


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def sample_bbox():
    """Sample bounding box for testing."""
    return BBox(x1=100.0, y1=100.0, x2=200.0, y2=120.0)


@pytest.fixture
def sample_text_span(sample_bbox):
    """Sample text span with Aadhaar number."""
    return TextSpan(
        span_id="span_1",
        text="Aadhaar: 1234 5678 9012",
        bbox=sample_bbox,
        page_no=1,
        language="en",
        ocr_confidence=0.95
    )


@pytest.fixture
def healthcare_text_span(sample_bbox):
    """Sample healthcare text span."""
    return TextSpan(
        span_id="span_medical",
        text="Patient: John Doe, MRN: MR123456789, diagnosed with diabetes, prescribed metformin",
        bbox=sample_bbox,
        page_no=1,
        language="en",
        ocr_confidence=0.92
    )


@pytest.fixture
def sample_page(sample_text_span):
    """Sample page with text spans."""
    return Page(
        page_no=1,
        page_size={"width": 595, "height": 842},
        spans=[sample_text_span]
    )


@pytest.fixture
def healthcare_page(healthcare_text_span):
    """Sample healthcare page with medical information."""
    return Page(
        page_no=1,
        page_size={"width": 595, "height": 842},
        spans=[healthcare_text_span]
    )


@pytest.fixture
def sample_analyze_request(sample_page):
    """Sample analyze request."""
    return AnalyzeRequest(
        document_id="test_doc_001",
        file_type="pdf",
        pages=[sample_page]
    )


@pytest.fixture
def healthcare_analyze_request(healthcare_page):
    """Sample healthcare analyze request."""
    return AnalyzeRequest(
        document_id="medical_doc_001",
        file_type="pdf",
        pages=[healthcare_page],
        options={
            "entities_to_detect": [
                "NAME", "MEDICAL_RECORD_NUMBER", "MEDICAL_CONDITION", "MEDICATION"
            ],
            "use_llm_validation": False,
            "languages": ["en"]
        }
    )


@pytest.fixture
def mixed_pii_text_spans():
    """Multiple text spans with various PII types."""
    bbox = BBox(x1=50.0, y1=50.0, x2=300.0, y2=70.0)
    
    return [
        TextSpan(
            span_id="span_1",
            text="Name: John Smith",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.95
        ),
        TextSpan(
            span_id="span_2",
            text="DOB: 01/15/1980",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.93
        ),
        TextSpan(
            span_id="span_3",
            text="Phone: +91-9876543210",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.97
        ),
        TextSpan(
            span_id="span_4",
            text="Email: john.smith@example.com",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.96
        ),
        TextSpan(
            span_id="span_5",
            text="Aadhaar: 1234-5678-9012",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.98
        ),
        TextSpan(
            span_id="span_6",
            text="PAN: ABCDE1234F",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.99
        )
    ]


@pytest.fixture
def medical_record_text_spans():
    """Text spans containing medical record information."""
    bbox = BBox(x1=50.0, y1=50.0, x2=400.0, y2=70.0)
    
    return [
        TextSpan(
            span_id="medical_1",
            text="Patient ID: PT987654321, Insurance: INS123456789",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.94
        ),
        TextSpan(
            span_id="medical_2",
            text="Medical Record Number: MR123456789",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.96
        ),
        TextSpan(
            span_id="medical_3",
            text="Diagnosed with hypertension and diabetes mellitus type 2",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.91
        ),
        TextSpan(
            span_id="medical_4",
            text="Prescribed: Lisinopril 10mg daily, Metformin 500mg twice daily",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.89
        ),
        TextSpan(
            span_id="medical_5",
            text="Treatment: Regular monitoring of blood glucose levels",
            bbox=bbox,
            page_no=1,
            language="en",
            ocr_confidence=0.93
        )
    ]
