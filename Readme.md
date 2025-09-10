# PII Detection Service - Render & Railway Deployment Ready

A powerful FastAPI-based service for detecting and analyzing Personally Identifiable Information (PII) and Protected Health Information (PHI) in documents using Microsoft Presidio, spaCy NLP, and optional LLM validation with Google Gemini. Specifically designed for healthcare contexts with HIPAA compliance considerations.

## 🚀 Render Deployment (Recommended)

### Quick Deploy to Render

1. **Create Render Web Service**
   - Go to [render.com](https://render.com)
   - Click "New" → "Web Service"
   - Connect your GitHub repository
   - Select the `pii-detection-service` directory

2. **Configure Build Settings**
   ```
   Build Command:
   pip install -r requirements-railway.txt && python -m spacy download en_core_web_sm
   
   Start Command:
   uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1
   ```

3. **Set Environment Variables**
   In your Render dashboard, set:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

4. **Verify Deployment**
   - Health check: `https://your-service.onrender.com/health`
   - API docs: `https://your-service.onrender.com/docs`

## 🚀 Railway Deployment (Alternative)

### Quick Deploy to Railway

1. **Create Railway Project**
   ```bash
   # Install Railway CLI
   npm install -g @railway/cli
   
   # Login and deploy
   railway login
   railway init
   railway up
   ```

2. **Set Environment Variables**
   In your Railway dashboard, set:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

3. **Verify Deployment**
   - Health check: `https://your-app.railway.app/health`
   - API docs: `https://your-app.railway.app/docs`

## 🚀 Features

- **Multi-layered PII/PHI Detection**: Combines rule-based, NER, and LLM validation
- **Healthcare-Focused**: Specialized detection for Protected Health Information (PHI)
- **HIPAA Compliance**: Risk assessment with healthcare compliance categories
- **Indian Document Support**: Custom recognizers for Aadhaar and PAN cards
- **Medical Entity Recognition**: Detects medical conditions, medications, and treatment information
- **Healthcare Identifiers**: Recognizes medical record numbers, patient IDs, and insurance numbers
- **Bounding Box Mapping**: Maps detected entities to document coordinates
- **Enhanced Risk Assessment**: Healthcare-specific risk scoring and recommendations
- **Multi-language Support**: English and Hindi text processing
- **FastAPI Integration**: RESTful API with automatic documentation

## 🏗️ Architecture

```mermaid
graph TB
    A[Client Request] --> B[FastAPI Router]
    B --> C[PII Detector Service]
    C --> D[Presidio Analyzer]
    C --> E[Custom Indian Recognizers]
    C --> F[spaCy NLP Pipeline]
    
    D --> G[Rule-based Detection]
    E --> H[Aadhaar/PAN Recognition]
    F --> I[Named Entity Recognition]
    
    G --> J[Entity Consolidation]
    H --> J
    I --> J
    
    J --> K{LLM Validation Enabled?}
    K -->|Yes| L[Google Gemini API]
    K -->|No| M[Direct Response]
    L --> N[Validated Entities]
    N --> O[Bbox Mapper]
    M --> O
    
    O --> P[Risk Assessment]
    P --> Q[JSON Response]
    Q --> R[Client]
    
    style A fill:#e1f5fe
    style Q fill:#e8f5e8
    style L fill:#fff3e0
    style C fill:#f3e5f5
```

## 📋 Prerequisites

- Python 3.12 or higher
- Docker (optional, for containerized deployment)
- Google Gemini API key (optional, for LLM validation)

## 🛠️ Local Development Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd pii-detection-service
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Download spaCy Model

```bash
python -m spacy download en_core_web_sm
```

### 5. Environment Configuration (Optional)

Create a `.env` file in the root directory for LLM validation:

```env
GEMINI_API_KEY=your_google_gemini_api_key_here
# or alternatively
GOOGLE_API_KEY=your_google_gemini_api_key_here
```

### 6. Run the Application

```bash
# Development mode with auto-reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Or using Python module
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Or directly
python app/main.py
```

The service will be available at:
- **API**: http://localhost:8000
- **Interactive Documentation**: http://localhost:8000/docs
- **ReDoc Documentation**: http://localhost:8000/redoc

## 🐳 Docker Deployment

### 1. Build Docker Image

```bash
docker build -t pii-detection-service .
```

### 2. Run Container

```bash
# Basic run
docker run -p 8000:8000 pii-detection-service

# With environment variables
docker run -p 8000:8000 -e GEMINI_API_KEY=your_api_key pii-detection-service

# With volume mount for logs
docker run -p 8000:8000 -v $(pwd)/logs:/app/logs pii-detection-service
```

### 3. Docker Compose (Optional)

Create a `docker-compose.yml` file:

```yaml
version: '3.8'
services:
  pii-detection:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped
```

Run with:
```bash
docker-compose up -d
```

## 📡 API Usage

### Health Check

```bash
curl -X GET "http://localhost:8000/api/v1/health"
```

**Response:**
```json
{
  "status": "healthy",
  "service": "pii-detection"
}
```

### PII Analysis Endpoint

**Endpoint:** `POST /api/v1/analyze`

### Sample Request

```bash
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "doc_001",
    "file_type": "pdf",
    "pages": [
      {
        "page_no": 1,
        "page_size": {"width": 595, "height": 842},
        "spans": [
          {
            "span_id": "span_1",
            "text": "Name: John Doe",
            "bbox": {"x1": 100, "y1": 100, "x2": 200, "y2": 120},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.95
          },
          {
            "span_id": "span_2", 
            "text": "Aadhaar: 1234 5678 9012",
            "bbox": {"x1": 100, "y1": 140, "x2": 250, "y2": 160},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.98
          },
          {
            "span_id": "span_3",
            "text": "Email: john.doe@example.com",
            "bbox": {"x1": 100, "y1": 180, "x2": 280, "y2": 200},
            "page_no": 1,
            "language": "en", 
            "ocr_confidence": 0.97
          },
          {
            "span_id": "span_4",
            "text": "PAN: ABCDE1234F",
            "bbox": {"x1": 100, "y1": 220, "x2": 200, "y2": 240},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.99
          }
        ]
      }
    ],
    "options": {
      "entities_to_detect": [
        "AADHAAR", "PAN", "PHONE", "EMAIL", "NAME", "ADDRESS", 
        "DATE_OF_BIRTH", "MEDICAL_RECORD_NUMBER", "PATIENT_ID",
        "INSURANCE_NUMBER", "MEDICAL_CONDITION", "MEDICATION"
      ],
      "use_llm_validation": false,
      "languages": ["en", "hi"]
    }
  }'
```

### Sample Response

```json
{
  "document_id": "doc_001",
  "entities": [
    {
      "type": "NAME",
      "value": "John ***",
      "confidence": 0.85,
      "method": "ner",
      "page_no": 1,
      "bbox": {
        "x1": 100,
        "y1": 100,
        "x2": 200,
        "y2": 120
      },
      "source_span_ids": ["span_1"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "AADHAAR",
      "value": "XXXX XXXX 9012",
      "confidence": 0.95,
      "method": "rule",
      "page_no": 1,
      "bbox": {
        "x1": 100,
        "y1": 140,
        "x2": 250,
        "y2": 160
      },
      "source_span_ids": ["span_2"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "EMAIL",
      "value": "j***.d**@example.com",
      "confidence": 0.99,
      "method": "rule",
      "page_no": 1,
      "bbox": {
        "x1": 100,
        "y1": 180,
        "x2": 280,
        "y2": 200
      },
      "source_span_ids": ["span_3"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "PAN",
      "value": "ABCDE****F",
      "confidence": 0.98,
      "method": "rule",
      "page_no": 1,
      "bbox": {
        "x1": 100,
        "y1": 220,
        "x2": 200,
        "y2": 240
      },
      "source_span_ids": ["span_4"],
      "language": "en",
      "validations": {}
    }
  ],
  "summary": {
    "counts": {
      "NAME": 1,
      "AADHAAR": 1,
      "EMAIL": 1,
      "PAN": 1
    },
    "overall_risk_score": 100,
    "compliance_category": "CRITICAL",
    "recommended_actions": [
      "redact AADHAAR fully",
      "mask PAN partially"
    ],
    "total_entities": 4,
    "hipaa_relevant": true
  },
  "warnings": []
}
```

### Healthcare Document Example

```bash
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "medical_record_001",
    "file_type": "pdf",
    "pages": [
      {
        "page_no": 1,
        "page_size": {"width": 595, "height": 842},
        "spans": [
          {
            "span_id": "span_1",
            "text": "Patient: John Smith, DOB: 01/15/1980, MRN: MR123456789",
            "bbox": {"x1": 50, "y1": 100, "x2": 400, "y2": 120},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.95
          },
          {
            "span_id": "span_2",
            "text": "Insurance: ABC12345678, diagnosed with diabetes mellitus",
            "bbox": {"x1": 50, "y1": 140, "x2": 400, "y2": 160},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.93
          },
          {
            "span_id": "span_3",
            "text": "Prescribed metformin 500mg twice daily",
            "bbox": {"x1": 50, "y1": 180, "x2": 300, "y2": 200},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.97
          }
        ]
      }
    ],
    "options": {
      "entities_to_detect": [
        "NAME", "DATE_OF_BIRTH", "MEDICAL_RECORD_NUMBER",
        "INSURANCE_NUMBER", "MEDICAL_CONDITION", "MEDICATION"
      ],
      "use_llm_validation": false,
      "languages": ["en"]
    }
  }'
```

**Healthcare Response Example:**
```json
{
  "document_id": "medical_record_001",
  "entities": [
    {
      "type": "NAME",
      "value": "John ***",
      "confidence": 0.85,
      "method": "ner",
      "page_no": 1,
      "bbox": {"x1": 50, "y1": 100, "x2": 400, "y2": 120},
      "source_span_ids": ["span_1"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "DATE_OF_BIRTH",
      "value": "**/**/****",
      "confidence": 0.90,
      "method": "rule",
      "page_no": 1,
      "bbox": {"x1": 50, "y1": 100, "x2": 400, "y2": 120},
      "source_span_ids": ["span_1"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "MEDICAL_RECORD_NUMBER",
      "value": "***6789",
      "confidence": 0.95,
      "method": "rule",
      "page_no": 1,
      "bbox": {"x1": 50, "y1": 100, "x2": 400, "y2": 120},
      "source_span_ids": ["span_1"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "MEDICAL_CONDITION",
      "value": "diabetes ***",
      "confidence": 0.88,
      "method": "rule",
      "page_no": 1,
      "bbox": {"x1": 50, "y1": 140, "x2": 400, "y2": 160},
      "source_span_ids": ["span_2"],
      "language": "en",
      "validations": {}
    },
    {
      "type": "MEDICATION",
      "value": "metformin ***",
      "confidence": 0.92,
      "method": "rule",
      "page_no": 1,
      "bbox": {"x1": 50, "y1": 180, "x2": 300, "y2": 200},
      "source_span_ids": ["span_3"],
      "language": "en",
      "validations": {}
    }
  ],
  "summary": {
    "counts": {
      "NAME": 1,
      "DATE_OF_BIRTH": 1,
      "MEDICAL_RECORD_NUMBER": 1,
      "MEDICAL_CONDITION": 1,
      "MEDICATION": 1
    },
    "overall_risk_score": 100,
    "compliance_category": "CRITICAL",
    "recommended_actions": [
      "secure medical record numbers",
      "redact Protected Health Information (PHI)",
      "mask birth dates (HIPAA requirement)"
    ],
    "total_entities": 5,
    "hipaa_relevant": true
  },
  "warnings": []
}
```

### Request with LLM Validation

```bash
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "doc_002",
    "file_type": "pdf",
    "pages": [
      {
        "page_no": 1,
        "page_size": {"width": 595, "height": 842},
        "spans": [
          {
            "span_id": "span_1",
            "text": "The patient Mr. Smith was born on 01/15/1980",
            "bbox": {"x1": 50, "y1": 100, "x2": 400, "y2": 120},
            "page_no": 1,
            "language": "en",
            "ocr_confidence": 0.95
          }
        ]
      }
    ],
    "options": {
      "entities_to_detect": ["NAME", "DATE_OF_BIRTH"],
      "use_llm_validation": true,
      "languages": ["en"]
    }
  }'
```

## 🔧 Configuration Options

### Supported Entity Types

#### Core Indian Identity Documents
- `AADHAAR`: Indian Aadhaar number
- `PAN`: Indian PAN card number

#### Contact & Demographic Information
- `PHONE`: Phone numbers
- `EMAIL`: Email addresses
- `NAME`: Person names
- `ADDRESS`: Physical addresses
- `AGE`: Age information
- `SEX`: Gender/sex information
- `GENDER`: Gender identity
- `DATE_OF_BIRTH`: Birth dates (HIPAA direct identifier)

#### Healthcare & Medical Identifiers
- `MEDICAL_RECORD_NUMBER`: Hospital/clinic medical record numbers
- `PATIENT_ID`: Unique patient identifiers
- `INSURANCE_NUMBER`: Health insurance policy numbers
- `ACCOUNT_NUMBER`: Medical billing account numbers

#### Protected Health Information (PHI)
- `MEDICAL_CONDITION`: Diagnoses, diseases, health conditions
- `MEDICATION`: Prescription drugs, medications, dosages
- `TREATMENT_INFO`: Treatment details, procedures, care information

#### Legacy/Other
- `SIGNATURE`: Signature markers

**Healthcare Context**: This expanded entity list covers the vast majority of Protected Health Information (PHI) and PII encountered in typical medical records, ensuring HIPAA compliance and comprehensive healthcare data protection.

### Detection Methods

- **rule**: Pattern-based detection (regex, rules)
- **ner**: Named Entity Recognition (spaCy)
- **hybrid**: Combination of rule + NER
- **llm**: LLM-validated detection

## 🧪 Testing

The project includes a comprehensive test suite covering unit tests, integration tests, and healthcare-specific scenarios.

### Test Structure

```
tests/
├── __init__.py                    # Test package
├── conftest.py                   # Test fixtures and configuration
├── test_models.py                # Unit tests for Pydantic models
├── test_pii_detector.py          # Unit tests for PII detector service
├── test_indian_recognizers.py    # Unit tests for Indian recognizers
├── test_endpoints.py             # Integration tests for API endpoints
└── test_healthcare_integration.py # Healthcare-specific integration tests
```

### Test Categories

#### 1. Unit Tests
- **Models Tests** (`test_models.py`): Pydantic model validation, entity types, request/response structures
- **PII Detector Tests** (`test_pii_detector.py`): Core detection logic, pattern matching, masking strategies
- **Indian Recognizers Tests** (`test_indian_recognizers.py`): Aadhaar, PAN, and Indian phone number detection

#### 2. Integration Tests
- **API Endpoints Tests** (`test_endpoints.py`): Full API workflow, error handling, LLM validation
- **Healthcare Integration Tests** (`test_healthcare_integration.py`): End-to-end healthcare scenarios

### Running Tests

#### Prerequisites
```bash
# Install test dependencies (if not already installed)
pip install pytest pytest-asyncio pytest-cov
```

#### Basic Test Execution
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_models.py -v

# Run specific test class
pytest tests/test_endpoints.py::TestAnalyzeEndpoint -v

# Run specific test method
pytest tests/test_pii_detector.py::TestPIIDetector::test_mask_value_aadhaar -v
```

#### Coverage Testing
```bash
# Run tests with coverage report
pytest --cov=app tests/

# Generate HTML coverage report
pytest --cov=app --cov-report=html tests/

# Coverage with missing lines
pytest --cov=app --cov-report=term-missing tests/
```

#### Healthcare-Specific Tests
```bash
# Run only healthcare integration tests
pytest tests/test_healthcare_integration.py -v

# Run tests for specific healthcare entities
pytest -k "healthcare or medical or phi" -v

# Run compliance-related tests
pytest -k "compliance or hipaa" -v
```

### Test Fixtures

The test suite includes comprehensive fixtures in `conftest.py`:

- **Basic Fixtures**: `sample_bbox`, `sample_text_span`, `sample_page`
- **Healthcare Fixtures**: `healthcare_text_span`, `medical_record_text_spans`
- **Request Fixtures**: `sample_analyze_request`, `healthcare_analyze_request`
- **Mixed Data Fixtures**: `mixed_pii_text_spans` for complex scenarios

### Key Test Coverage Areas

#### 1. Entity Detection
- ✅ All 17 entity types (PII + PHI)
- ✅ Indian-specific patterns (Aadhaar, PAN, Phone)
- ✅ Healthcare patterns (Medical conditions, medications, identifiers)
- ✅ Pattern edge cases and boundary conditions

#### 2. API Functionality
- ✅ Request/response validation
- ✅ Error handling and status codes
- ✅ LLM validation workflows
- ✅ Configuration options

#### 3. Healthcare Compliance
- ✅ HIPAA-relevant entity detection
- ✅ Compliance category assignment
- ✅ Healthcare-specific recommendations
- ✅ PHI masking strategies

#### 4. Data Security
- ✅ Proper masking for different entity types
- ✅ Risk assessment calculations
- ✅ Summary generation logic

### Sample Test Commands

```bash
# Test basic PII detection
pytest tests/test_pii_detector.py::TestPIIDetector::test_mask_value_aadhaar -v

# Test healthcare pattern detection
pytest tests/test_healthcare_integration.py::TestHealthcareIntegration::test_medical_condition_detection_patterns -v

# Test API endpoints
pytest tests/test_endpoints.py::TestAnalyzeEndpoint::test_analyze_healthcare_request -v

# Test Indian recognizers
pytest tests/test_indian_recognizers.py::TestAadhaarRecognizer::test_valid_aadhaar_patterns -v

# Run all model validation tests
pytest tests/test_models.py -v
```

### Continuous Integration

For CI/CD pipelines, use:

```bash
# Fast test run (skip slow integration tests)
pytest -m "not slow" --cov=app tests/

# Full test suite with coverage
pytest --cov=app --cov-report=xml tests/

# Check test coverage threshold
pytest --cov=app --cov-fail-under=80 tests/
```

### Manual Testing

#### Interactive API Testing
Use the interactive documentation at http://localhost:8000/docs to test the API manually.

#### Sample Test Data
```bash
# Test with sample healthcare document
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d @tests/sample_healthcare_request.json

# Test health endpoint
curl -X GET "http://localhost:8000/api/v1/health"
```

### Test Data Validation

The test suite validates:
- ✅ 17 entity types with proper categorization
- ✅ Healthcare-specific patterns and terminology
- ✅ Indian identity document formats
- ✅ HIPAA compliance requirements
- ✅ Risk assessment accuracy
- ✅ Proper masking for all entity types

### Debugging Tests

```bash
# Run tests with debugging output
pytest -v -s tests/

# Run single test with detailed output
pytest tests/test_endpoints.py::TestAnalyzeEndpoint::test_analyze_healthcare_request -v -s

# Run tests and drop into debugger on failure
pytest --pdb tests/
```

## 📝 Development

### Code Formatting

```bash
# Format code with black
black app/

# Check code style
flake8 app/
```

### Project Structure

```
pii-detection-service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app
│   ├── models.py              # Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── pii_detector.py    # Core PII detection logic
│   │   ├── llm_validator.py   # LLM validation service
│   │   └── indian_recognizers.py # Custom Aadhaar/PAN recognizers
│   ├── api/
│   │   ├── __init__.py
│   │   └── endpoints.py       # API routes and handlers
│   └── utils/
│       ├── __init__.py
│       └── bbox_mapper.py     # Bounding box utilities
├── tests/                     # Test files
├── requirements.txt           # Python dependencies
├── Dockerfile                # Docker configuration
├── .gitignore                # Git ignore rules
└── README.md                 # This file
```

## 🔒 Security Considerations

- Set proper CORS origins in production
- Use environment variables for API keys
- Implement rate limiting for production use
- Consider data retention policies for PII
- Audit logs for compliance requirements

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

1. **spaCy model not found**: Run `python -m spacy download en_core_web_sm`
2. **Port already in use**: Change the port with `--port 8001`
3. **LLM validation not working**: Check your `GEMINI_API_KEY` environment variable
4. **Docker build fails**: Ensure you have sufficient disk space and memory

### Support

For issues and questions:
- Check the [Issues](https://github.com/your-repo/issues) page
- Review the API documentation at `/docs`
- Enable debug logging by setting `LOG_LEVEL=DEBUG`

---

**Last Updated**: 09-08-2025