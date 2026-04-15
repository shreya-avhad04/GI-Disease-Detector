import requests
import sys
import base64
from datetime import datetime
import json

class GITractAPITester:
    def __init__(self, base_url="https://disease-detector-18.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {}
        
        print(f"\n🔍 Testing {name}...")
        print(f"URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, headers=headers, timeout=60)
                else:
                    headers['Content-Type'] = 'application/json'
                    response = requests.post(url, json=data, headers=headers, timeout=60)

            print(f"Response Status: {response.status_code}")
            
            success = response.status_code == expected_status
            details = ""
            
            if not success:
                details = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    details += f" - {error_detail}"
                except:
                    details += f" - {response.text[:200]}"
            
            self.log_test(name, success, details)
            
            if success:
                try:
                    return response.json()
                except:
                    return response.text
            else:
                return None

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return None

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_categories_endpoint(self):
        """Test categories endpoint"""
        result = self.run_test("Categories Endpoint", "GET", "categories", 200)
        if result:
            expected_categories = [
                "dyed-lifted-polyps",
                "dyed-resection-margins", 
                "normal-cecum",
                "polyps",
                "normal-pylorus",
                "normal-z-line",
                "esophagitis"
            ]
            
            if 'categories' in result:
                categories = result['categories']
                if set(categories) == set(expected_categories):
                    self.log_test("Categories Content Validation", True)
                else:
                    self.log_test("Categories Content Validation", False, 
                                f"Expected {expected_categories}, got {categories}")
            else:
                self.log_test("Categories Content Validation", False, "No 'categories' key in response")
        
        return result

    def test_history_endpoint(self):
        """Test history endpoint"""
        return self.run_test("History Endpoint", "GET", "history", 200)

    def test_classify_endpoint(self):
        """Test classify endpoint with a real image"""
        print(f"\n🔍 Testing Image Classification...")
        
        # Load test image
        test_image_path = "/app/test_images/polyps/3674e96e-0e57-4e40-bb9b-f1faba65018a.jpg"
        
        try:
            with open(test_image_path, 'rb') as f:
                image_data = f.read()
            
            files = {
                'file': ('test_polyp.jpg', image_data, 'image/jpeg')
            }
            
            print(f"Uploading image: {test_image_path}")
            print(f"Image size: {len(image_data)} bytes")
            
            result = self.run_test("Image Classification", "POST", "classify", 200, files=files)
            
            if result:
                # Validate response structure
                required_fields = ['id', 'predicted_category', 'confidence', 'analysis', 'image_name', 'timestamp']
                missing_fields = [field for field in required_fields if field not in result]
                
                if not missing_fields:
                    self.log_test("Classification Response Structure", True)
                    
                    # Validate confidence levels
                    confidence = result.get('confidence', '').lower()
                    if confidence in ['high', 'medium', 'low']:
                        self.log_test("Confidence Level Validation", True)
                    else:
                        self.log_test("Confidence Level Validation", False, 
                                    f"Invalid confidence: {confidence}")
                    
                    # Check if predicted category is valid
                    predicted_category = result.get('predicted_category', '')
                    expected_categories = [
                        "dyed-lifted-polyps", "dyed-resection-margins", "normal-cecum",
                        "polyps", "normal-pylorus", "normal-z-line", "esophagitis"
                    ]
                    
                    if predicted_category in expected_categories:
                        self.log_test("Predicted Category Validation", True)
                    else:
                        self.log_test("Predicted Category Validation", False, 
                                    f"Invalid category: {predicted_category}")
                        
                else:
                    self.log_test("Classification Response Structure", False, 
                                f"Missing fields: {missing_fields}")
            
            return result
            
        except FileNotFoundError:
            self.log_test("Image Classification", False, f"Test image not found: {test_image_path}")
            return None
        except Exception as e:
            self.log_test("Image Classification", False, f"Exception: {str(e)}")
            return None

    def test_invalid_file_upload(self):
        """Test classify endpoint with invalid file"""
        print(f"\n🔍 Testing Invalid File Upload...")
        
        # Create a text file instead of image
        files = {
            'file': ('test.txt', b'This is not an image', 'text/plain')
        }
        
        # This should fail with 500 or 400
        result = self.run_test("Invalid File Upload", "POST", "classify", 500, files=files)
        return result

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting GI Tract Disease Classification API Tests")
        print("=" * 60)
        
        # Test basic endpoints
        self.test_root_endpoint()
        self.test_categories_endpoint()
        self.test_history_endpoint()
        
        # Test classification with valid image
        classification_result = self.test_classify_endpoint()
        
        # Test invalid file upload
        self.test_invalid_file_upload()
        
        # Test history again to see if classification was saved
        if classification_result:
            print(f"\n🔍 Re-testing History after Classification...")
            history_result = self.test_history_endpoint()
            if history_result and len(history_result) > 0:
                self.log_test("History Updated After Classification", True)
            else:
                self.log_test("History Updated After Classification", False, 
                            "History is empty after classification")

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("⚠️  Some tests failed. Check details above.")
            return 1

def main():
    tester = GITractAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())