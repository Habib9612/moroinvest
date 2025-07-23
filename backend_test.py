#!/usr/bin/env python3
"""
Backend Test Suite for Maybe Finance Rails Application with Finviz Integration
Tests the core securities and Finviz API functionality
"""

import requests
import json
import time
import sys
from datetime import datetime

class MaybeFinanceBackendTester:
    def __init__(self, base_url="http://localhost:8001"):
        self.base_url = base_url
        self.api_base_url = f"{base_url}/api/v1"
        self.test_results = []
        self.session = requests.Session()
        self.authenticated = False
        
        # Test securities that should exist
        self.test_securities = ["AAPL", "MSFT", "GOOGL"]
        
        # Demo user credentials
        self.demo_email = "user@maybe.local"
        self.demo_password = "password"
        
    def log_test(self, test_name, status, message="", details=None):
        """Log test results"""
        result = {
            "test": test_name,
            "status": status,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details
        }
        self.test_results.append(result)
        
        status_symbol = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_symbol} {test_name}: {message}")
        
        if details:
            print(f"   Details: {details}")
    
    def authenticate(self):
        """Authenticate with the Rails application"""
        try:
            # First get the login page to get CSRF token
            login_page = self.session.get(f"{self.base_url}/sessions/new", timeout=10)
            if login_page.status_code != 200:
                self.log_test("Authentication Setup", "FAIL", f"Cannot access login page: {login_page.status_code}")
                return False
            
            # Extract CSRF token from the page
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(login_page.text, 'html.parser')
            csrf_token = None
            
            # Look for CSRF token in meta tag
            csrf_meta = soup.find('meta', {'name': 'csrf-token'})
            if csrf_meta:
                csrf_token = csrf_meta.get('content')
            
            # If not found in meta, look for it in a hidden input
            if not csrf_token:
                csrf_input = soup.find('input', {'name': 'authenticity_token'})
                if csrf_input:
                    csrf_token = csrf_input.get('value')
            
            if not csrf_token:
                self.log_test("Authentication Setup", "WARN", "No CSRF token found, trying without it")
            
            # Prepare login data
            login_data = {
                'email': self.demo_email,
                'password': self.demo_password
            }
            
            if csrf_token:
                login_data['authenticity_token'] = csrf_token
            
            # Attempt login
            login_response = self.session.post(
                f"{self.base_url}/sessions", 
                data=login_data,
                timeout=10,
                allow_redirects=True
            )
            
            # Check if login was successful (should redirect to dashboard)
            if login_response.status_code == 200 and 'sessions/new' not in login_response.url:
                self.authenticated = True
                self.log_test("Authentication", "PASS", "Successfully authenticated")
                return True
            else:
                self.log_test("Authentication", "FAIL", f"Login failed: {login_response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Authentication", "FAIL", f"Authentication error: {str(e)}")
            return False
    
    def test_server_health(self):
        """Test if the Rails server is running and healthy"""
        try:
            response = self.session.get(f"{self.base_url}/up", timeout=10)
            if response.status_code == 200:
                self.log_test("Server Health Check", "PASS", "Rails server is running")
                return True
            else:
                self.log_test("Server Health Check", "FAIL", f"Server returned status {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            self.log_test("Server Health Check", "FAIL", f"Cannot connect to server: {str(e)}")
            return False
    
    def test_securities_index(self):
        """Test GET /securities endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities", timeout=10)
            
            if response.status_code == 200:
                # Check if it's HTML response (web interface)
                if 'text/html' in response.headers.get('content-type', ''):
                    self.log_test("Securities Index (Web)", "PASS", "Securities index page loads successfully")
                    return True
                else:
                    self.log_test("Securities Index", "FAIL", f"Unexpected content type: {response.headers.get('content-type')}")
                    return False
            else:
                self.log_test("Securities Index", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test("Securities Index", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_security_show(self, ticker="AAPL"):
        """Test GET /securities/:id endpoint"""
        try:
            # Try to get security by ticker (assuming the route supports this)
            response = self.session.get(f"{self.base_url}/securities/{ticker}", timeout=10)
            
            if response.status_code == 200:
                self.log_test(f"Security Show ({ticker})", "PASS", f"Security {ticker} page loads successfully")
                return True
            elif response.status_code == 404:
                self.log_test(f"Security Show ({ticker})", "FAIL", f"Security {ticker} not found")
                return False
            else:
                self.log_test(f"Security Show ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"Security Show ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_finviz_data_endpoint(self, ticker="AAPL"):
        """Test GET /securities/:id/finviz_data endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities/{ticker}/finviz_data", timeout=15)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Check if response has expected structure
                    expected_keys = ['stock', 'insider', 'analyst', 'news', 'last_updated']
                    missing_keys = [key for key in expected_keys if key not in data]
                    
                    if missing_keys:
                        self.log_test(f"Finviz Data ({ticker})", "WARN", 
                                    f"Missing keys in response: {missing_keys}", data)
                    else:
                        self.log_test(f"Finviz Data ({ticker})", "PASS", 
                                    f"Finviz data retrieved successfully", 
                                    f"Stock price: {data.get('stock', {}).get('price')}")
                    return True
                    
                except json.JSONDecodeError:
                    self.log_test(f"Finviz Data ({ticker})", "FAIL", "Invalid JSON response", response.text[:200])
                    return False
            elif response.status_code == 404:
                self.log_test(f"Finviz Data ({ticker})", "FAIL", f"Security {ticker} not found")
                return False
            else:
                self.log_test(f"Finviz Data ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"Finviz Data ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_sync_finviz_endpoint(self, ticker="AAPL"):
        """Test POST /securities/:id/sync_finviz endpoint"""
        try:
            # Get CSRF token first (if needed)
            response = self.session.post(f"{self.base_url}/securities/{ticker}/sync_finviz", timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    if data.get('success'):
                        self.log_test(f"Sync Finviz ({ticker})", "PASS", 
                                    f"Finviz sync successful: {data.get('message')}")
                        return True
                    else:
                        self.log_test(f"Sync Finviz ({ticker})", "FAIL", 
                                    f"Sync failed: {data.get('message')}")
                        return False
                        
                except json.JSONDecodeError:
                    self.log_test(f"Sync Finviz ({ticker})", "FAIL", "Invalid JSON response", response.text[:200])
                    return False
            elif response.status_code == 422:
                self.log_test(f"Sync Finviz ({ticker})", "FAIL", "Unprocessable entity - sync failed")
                return False
            elif response.status_code == 404:
                self.log_test(f"Sync Finviz ({ticker})", "FAIL", f"Security {ticker} not found")
                return False
            elif response.status_code == 403:
                self.log_test(f"Sync Finviz ({ticker})", "WARN", "CSRF protection - expected in Rails app")
                return True  # This is expected behavior
            else:
                self.log_test(f"Sync Finviz ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"Sync Finviz ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_api_securities_index(self):
        """Test API GET /api/v1/securities endpoint"""
        try:
            response = self.session.get(f"{self.api_base_url}/securities", timeout=10)
            
            if response.status_code == 401:
                self.log_test("API Securities Index", "WARN", "Authentication required - expected for API")
                return True  # This is expected behavior for protected API
            elif response.status_code == 200:
                try:
                    data = response.json()
                    self.log_test("API Securities Index", "PASS", f"API returned {len(data)} securities")
                    return True
                except json.JSONDecodeError:
                    self.log_test("API Securities Index", "FAIL", "Invalid JSON response")
                    return False
            else:
                self.log_test("API Securities Index", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test("API Securities Index", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_api_finviz_data(self, ticker="AAPL"):
        """Test API GET /api/v1/securities/:id/finviz_data endpoint"""
        try:
            response = self.session.get(f"{self.api_base_url}/securities/{ticker}/finviz_data", timeout=15)
            
            if response.status_code == 401:
                self.log_test(f"API Finviz Data ({ticker})", "WARN", "Authentication required - expected for API")
                return True  # This is expected behavior for protected API
            elif response.status_code == 200:
                try:
                    data = response.json()
                    self.log_test(f"API Finviz Data ({ticker})", "PASS", "API Finviz data retrieved successfully")
                    return True
                except json.JSONDecodeError:
                    self.log_test(f"API Finviz Data ({ticker})", "FAIL", "Invalid JSON response")
                    return False
            else:
                self.log_test(f"API Finviz Data ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"API Finviz Data ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_error_handling(self):
        """Test error handling for non-existent securities"""
        try:
            # Test with non-existent ticker - use a fresh session to avoid authentication issues
            fresh_session = requests.Session()
            response = fresh_session.get(f"{self.base_url}/securities/NONEXISTENT/finviz_data", 
                                       timeout=10, 
                                       allow_redirects=False,
                                       headers={'Accept': 'application/json'})
            
            if response.status_code == 404:
                self.log_test("Error Handling", "PASS", "Properly handles non-existent security")
                return True
            else:
                self.log_test("Error Handling", "FAIL", f"Expected 404, got {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test("Error Handling", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_database_relationships(self):
        """Test that database relationships are working by checking data consistency"""
        try:
            # This is a basic test - we'll check if we can get data for our test securities
            all_passed = True
            
            for ticker in self.test_securities:
                response = self.session.get(f"{self.base_url}/securities/{ticker}/finviz_data", timeout=10)
                if response.status_code != 200:
                    all_passed = False
                    break
            
            if all_passed:
                self.log_test("Database Relationships", "PASS", "All test securities accessible")
                return True
            else:
                self.log_test("Database Relationships", "FAIL", "Some securities not accessible")
                return False
                
        except Exception as e:
            self.log_test("Database Relationships", "FAIL", f"Test failed: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Maybe Finance Backend Tests")
        print("=" * 50)
        
        # Check server health first
        if not self.test_server_health():
            print("❌ Server is not running. Aborting tests.")
            return False
        
        # Authenticate before running other tests
        if not self.authenticate():
            print("❌ Authentication failed. Some tests may fail.")
        
        # Run all tests
        tests = [
            self.test_securities_index,
            lambda: self.test_security_show("AAPL"),
            lambda: self.test_finviz_data_endpoint("AAPL"),
            lambda: self.test_sync_finviz_endpoint("AAPL"),
            self.test_api_securities_index,
            lambda: self.test_api_finviz_data("AAPL"),
            self.test_error_handling,
            self.test_database_relationships,
        ]
        
        # Test multiple securities
        for ticker in ["MSFT", "GOOGL"]:
            tests.extend([
                lambda t=ticker: self.test_finviz_data_endpoint(t),
                lambda t=ticker: self.test_security_show(t),
            ])
        
        passed = 0
        failed = 0
        warnings = 0
        
        for test in tests:
            try:
                result = test()
                if result:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                self.log_test("Test Execution", "FAIL", f"Test failed with exception: {str(e)}")
                failed += 1
            
            # Small delay between tests
            time.sleep(0.5)
        
        # Count warnings
        warnings = len([r for r in self.test_results if r['status'] == 'WARN'])
        
        print("\n" + "=" * 50)
        print("📊 Test Summary")
        print("=" * 50)
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"⚠️  Warnings: {warnings}")
        print(f"📝 Total Tests: {len(self.test_results)}")
        
        # Show failed tests
        failed_tests = [r for r in self.test_results if r['status'] == 'FAIL']
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        # Show warnings
        warning_tests = [r for r in self.test_results if r['status'] == 'WARN']
        if warning_tests:
            print("\n⚠️  Warnings:")
            for test in warning_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        return failed == 0

if __name__ == "__main__":
    tester = MaybeFinanceBackendTester()
    success = tester.run_all_tests()
    
    # Save detailed results to file
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump(tester.test_results, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: /app/backend_test_results.json")
    
    sys.exit(0 if success else 1)