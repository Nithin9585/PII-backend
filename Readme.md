# PII Detection Service

A powerful FastAPI-based service for detecting and analyzing Personally Identifiable Information (PII) in documents using Microsoft Presidio, spaCy NLP, and optional LLM validation with Google Gemini.

## 🚀 Features

- **Multi-layered PII Detection**: Combines rule-based, NER, and LLM validation
- **Indian Document Support**: Custom recognizers for Aadhaar and PAN cards
- **Bounding Box Mapping**: Maps detected entities to document coordinates
- **Risk Assessment**: Provides security risk scores and recommendations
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
      "entities_to_detect": ["AADHAAR", "PAN", "EMAIL", "NAME"],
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
    "recommended_actions": [
      "redact AADHAAR fully",
      "mask PAN partially"
    ]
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
      "entities_to_detect": ["NAME", "AGE"],
      "use_llm_validation": true,
      "languages": ["en"]
    }
  }'
```

## 🔧 Configuration Options

### Supported Entity Types

- `AADHAAR`: Indian Aadhaar number
- `PAN`: Indian PAN card number
- `PHONE`: Phone numbers
- `EMAIL`: Email addresses
- `NAME`: Person names
- `ADDRESS`: Physical addresses
- `SIGNATURE`: Signature markers
- `AGE`: Age information
- `SEX`: Gender/sex information
- `GENDER`: Gender identity

### Detection Methods

- **rule**: Pattern-based detection (regex, rules)
- **ner**: Named Entity Recognition (spaCy)
- **hybrid**: Combination of rule + NER
- **llm**: LLM-validated detection

## 🧪 Testing

### Run Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_endpoints.py -v
```

### Manual Testing

Use the interactive documentation at http://localhost:8000/docs to test the API manually.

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

**Last Updated**: 09-08 2025