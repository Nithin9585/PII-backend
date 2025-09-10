import requests
import json

def test_pii_service(base_url="http://localhost:8000"):
    """Test the PII Detection service endpoints"""
    
    print(f"🧪 Testing PII Detection Service at {base_url}")
    print("=" * 60)
    
    # Test 1: Health Check
    print("1️⃣ Testing health endpoint...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    print()
    
    # Test 2: Root endpoint
    print("2️⃣ Testing root endpoint...")
    try:
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("✅ Root endpoint passed")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Root endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Root endpoint error: {e}")
    
    print()
    
    # Test 3: PII Analysis endpoint
    print("3️⃣ Testing PII analysis endpoint...")
    
    # Sample data with PII
    test_data = {
        "pages": [
            {
                "page_number": 1,
                "spans": [
                    {
                        "text": "John Doe",
                        "position": {"x": 100, "y": 200, "width": 80, "height": 20}
                    },
                    {
                        "text": "john.doe@email.com",
                        "position": {"x": 100, "y": 240, "width": 150, "height": 20}
                    },
                    {
                        "text": "+1-555-123-4567",
                        "position": {"x": 100, "y": 280, "width": 120, "height": 20}
                    },
                    {
                        "text": "123 Main St, Anytown, NY 12345",
                        "position": {"x": 100, "y": 320, "width": 200, "height": 20}
                    },
                    {
                        "text": "SSN: 123-45-6789",
                        "position": {"x": 100, "y": 360, "width": 120, "height": 20}
                    }
                ]
            }
        ]
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/v1/analyze",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            print("✅ PII analysis test passed")
            result = response.json()
            
            print(f"   Total entities found: {len(result.get('entities', []))}")
            print(f"   Risk score: {result.get('risk_score', 'N/A')}")
            print(f"   Risk level: {result.get('risk_level', 'N/A')}")
            
            # Show detected entities
            entities = result.get('entities', [])
            if entities:
                print("   Detected entities:")
                for i, entity in enumerate(entities[:5]):  # Show first 5
                    print(f"     {i+1}. {entity.get('label', 'N/A')}: '{entity.get('text', 'N/A')}' "
                          f"(confidence: {entity.get('confidence', 0):.2f})")
            
            # Show compliance info
            compliance = result.get('compliance_frameworks', [])
            if compliance:
                print(f"   Compliance frameworks affected: {', '.join(compliance)}")
        else:
            print(f"❌ PII analysis test failed: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"❌ PII analysis test error: {e}")
    
    print()
    
    # Test 4: API Documentation
    print("4️⃣ Testing API documentation...")
    try:
        response = requests.get(f"{base_url}/docs")
        if response.status_code == 200:
            print("✅ API documentation accessible")
        else:
            print(f"❌ API documentation failed: {response.status_code}")
    except Exception as e:
        print(f"❌ API documentation error: {e}")
    
    print()
    print("🏁 Testing complete!")

if __name__ == "__main__":
    import sys
    
    # Allow custom URL via command line
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    test_pii_service(url)
