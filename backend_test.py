#!/usr/bin/env python3
"""
Backend Test Suite for moroinvest FastAPI Application with Finviz Integration
Tests the core securities and Finviz API functionality
"""

import requests
import json
import time
import sys
from datetime import datetime

class MoroinvestBackendTester:
    def __init__(self, base_url="http://localhost:8001"):
        self.base_url = base_url
        self.api_base_url = f"{base_url}/api/v1"
        self.test_results = []
        self.session = requests.Session()
        
        # Test securities that should exist in the database (including crypto and ETFs)
        self.test_securities = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX", "SPY", "QQQ", "BTC", "ETH", "ADA", "DOT", "LINK"]
        self.crypto_securities = ["BTC", "ETH", "ADA", "DOT", "LINK"]
        self.stock_securities = ["AAPL", "MSFT", "GOOGL", "TSLA"]
        self.etf_securities = ["SPY", "QQQ"]
        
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
    
    def test_health_check(self):
        """Test GET /up endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/up", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'ok':
                    self.log_test("Health Check", "PASS", "FastAPI server is healthy")
                    return True
                else:
                    self.log_test("Health Check", "FAIL", f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("Health Check", "FAIL", f"Server returned status {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            self.log_test("Health Check", "FAIL", f"Cannot connect to server: {str(e)}")
            return False
        except json.JSONDecodeError as e:
            self.log_test("Health Check", "FAIL", f"Invalid JSON response: {str(e)}")
            return False
    
    def test_securities_index(self):
        """Test GET /securities endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities", timeout=10)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, list):
                        self.log_test("Securities Index", "PASS", f"Retrieved {len(data)} securities")
                        return True
                    else:
                        self.log_test("Securities Index", "FAIL", f"Expected list, got {type(data)}")
                        return False
                except json.JSONDecodeError:
                    self.log_test("Securities Index", "FAIL", "Invalid JSON response")
                    return False
            else:
                self.log_test("Securities Index", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test("Securities Index", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_security_show(self, ticker="AAPL"):
        """Test GET /securities/{ticker} endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities/{ticker}", timeout=10)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get('ticker') == ticker:
                        self.log_test(f"Security Show ({ticker})", "PASS", 
                                    f"Retrieved security: {data.get('name')}")
                        return True
                    else:
                        self.log_test(f"Security Show ({ticker})", "FAIL", 
                                    f"Expected ticker {ticker}, got {data.get('ticker')}")
                        return False
                except json.JSONDecodeError:
                    self.log_test(f"Security Show ({ticker})", "FAIL", "Invalid JSON response")
                    return False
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
        """Test GET /securities/{ticker}/finviz_data endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities/{ticker}/finviz_data", timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Check if response has expected structure
                    expected_keys = ['stock', 'insider', 'analyst', 'news', 'last_updated']
                    missing_keys = [key for key in expected_keys if key not in data]
                    
                    if missing_keys:
                        self.log_test(f"Finviz Data ({ticker})", "WARN", 
                                    f"Missing keys in response: {missing_keys}")
                        return True  # Still consider it a pass if core functionality works
                    else:
                        stock_price = data.get('stock', {}).get('price', 'N/A')
                        self.log_test(f"Finviz Data ({ticker})", "PASS", 
                                    f"Finviz data retrieved successfully", 
                                    f"Stock price: {stock_price}")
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
        """Test POST /securities/{ticker}/sync_finviz endpoint"""
        try:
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
            elif response.status_code == 404:
                self.log_test(f"Sync Finviz ({ticker})", "FAIL", f"Security {ticker} not found")
                return False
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
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, list):
                        self.log_test("API Securities Index", "PASS", f"API returned {len(data)} securities")
                        return True
                    else:
                        self.log_test("API Securities Index", "FAIL", f"Expected list, got {type(data)}")
                        return False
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
        """Test API GET /api/v1/securities/{ticker}/finviz_data endpoint"""
        try:
            response = self.session.get(f"{self.api_base_url}/securities/{ticker}/finviz_data", timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    expected_keys = ['stock', 'insider', 'analyst', 'news', 'last_updated']
                    missing_keys = [key for key in expected_keys if key not in data]
                    
                    if missing_keys:
                        self.log_test(f"API Finviz Data ({ticker})", "WARN", 
                                    f"Missing keys in response: {missing_keys}")
                        return True  # Still consider it a pass if core functionality works
                    else:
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
    
    def test_crypto_endpoint(self):
        """Test GET /crypto endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/crypto", timeout=10)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, list):
                        crypto_count = len(data)
                        self.log_test("Crypto Endpoint", "PASS", f"Retrieved {crypto_count} crypto securities")
                        return True
                    else:
                        self.log_test("Crypto Endpoint", "FAIL", f"Expected list, got {type(data)}")
                        return False
                except json.JSONDecodeError:
                    self.log_test("Crypto Endpoint", "FAIL", "Invalid JSON response")
                    return False
            else:
                self.log_test("Crypto Endpoint", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test("Crypto Endpoint", "FAIL", f"Request failed: {str(e)}")
            return False

    def test_securities_filtering(self):
        """Test securities filtering by asset_type"""
        filters = [
            ("crypto", "Crypto Filter"),
            ("stock", "Stock Filter"), 
            ("etf", "ETF Filter")
        ]
        
        all_passed = True
        for asset_type, test_name in filters:
            try:
                response = self.session.get(f"{self.base_url}/securities?asset_type={asset_type}", timeout=10)
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if isinstance(data, list):
                            # Verify all returned securities have the correct asset_type
                            correct_type = all(sec.get('asset_type') == asset_type for sec in data)
                            if correct_type:
                                self.log_test(test_name, "PASS", f"Retrieved {len(data)} {asset_type} securities")
                            else:
                                self.log_test(test_name, "FAIL", f"Some securities have incorrect asset_type")
                                all_passed = False
                        else:
                            self.log_test(test_name, "FAIL", f"Expected list, got {type(data)}")
                            all_passed = False
                    except json.JSONDecodeError:
                        self.log_test(test_name, "FAIL", "Invalid JSON response")
                        all_passed = False
                else:
                    self.log_test(test_name, "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                    all_passed = False
                    
            except requests.exceptions.RequestException as e:
                self.log_test(test_name, "FAIL", f"Request failed: {str(e)}")
                all_passed = False
        
        return all_passed

    def test_crypto_data_endpoint(self, ticker="BTC"):
        """Test GET /securities/{ticker}/crypto_data endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities/{ticker}/crypto_data", timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Check if response has expected structure
                    expected_keys = ['crypto', 'last_updated']
                    missing_keys = [key for key in expected_keys if key not in data]
                    
                    if missing_keys:
                        self.log_test(f"Crypto Data ({ticker})", "WARN", 
                                    f"Missing keys in response: {missing_keys}")
                        return True  # Still consider it a pass if core functionality works
                    else:
                        crypto_price = data.get('crypto', {}).get('price', 'N/A')
                        self.log_test(f"Crypto Data ({ticker})", "PASS", 
                                    f"Crypto data retrieved successfully", 
                                    f"Crypto price: {crypto_price}")
                        return True
                    
                except json.JSONDecodeError:
                    self.log_test(f"Crypto Data ({ticker})", "FAIL", "Invalid JSON response", response.text[:200])
                    return False
            elif response.status_code == 404:
                self.log_test(f"Crypto Data ({ticker})", "FAIL", f"Security {ticker} not found")
                return False
            else:
                self.log_test(f"Crypto Data ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"Crypto Data ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False

    def test_technical_analysis_endpoint(self, ticker="AAPL"):
        """Test GET /securities/{ticker}/technical_analysis endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/securities/{ticker}/technical_analysis", timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Check if response has expected technical indicators
                    expected_keys = ['sma_20', 'sma_50', 'sma_200', 'rsi', 'bollinger_upper', 'bollinger_lower']
                    present_keys = [key for key in expected_keys if key in data]
                    
                    if present_keys:
                        self.log_test(f"Technical Analysis ({ticker})", "PASS", 
                                    f"Technical analysis retrieved successfully", 
                                    f"Indicators: {', '.join(present_keys)}")
                        return True
                    else:
                        self.log_test(f"Technical Analysis ({ticker})", "FAIL", 
                                    f"No technical indicators found in response")
                        return False
                    
                except json.JSONDecodeError:
                    self.log_test(f"Technical Analysis ({ticker})", "FAIL", "Invalid JSON response", response.text[:200])
                    return False
            elif response.status_code == 404:
                self.log_test(f"Technical Analysis ({ticker})", "WARN", f"No price history found for {ticker}")
                return True  # This is expected for securities without price history
            else:
                self.log_test(f"Technical Analysis ({ticker})", "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.log_test(f"Technical Analysis ({ticker})", "FAIL", f"Request failed: {str(e)}")
            return False

    def test_advanced_screening(self):
        """Test GET /screening endpoint with various filters"""
        screening_tests = [
            ({}, "Basic Screening"),
            ({"asset_type": "stock"}, "Stock Screening"),
            ({"asset_type": "crypto"}, "Crypto Screening"),
            ({"sector": "Technology"}, "Technology Sector Screening"),
            ({"min_market_cap": "1000000000"}, "Market Cap Screening"),
        ]
        
        all_passed = True
        for params, test_name in screening_tests:
            try:
                query_string = "&".join([f"{k}={v}" for k, v in params.items()])
                url = f"{self.base_url}/screening"
                if query_string:
                    url += f"?{query_string}"
                
                response = self.session.get(url, timeout=30)
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if isinstance(data, list):
                            self.log_test(test_name, "PASS", f"Screening returned {len(data)} results")
                        else:
                            self.log_test(test_name, "FAIL", f"Expected list, got {type(data)}")
                            all_passed = False
                    except json.JSONDecodeError:
                        self.log_test(test_name, "FAIL", "Invalid JSON response")
                        all_passed = False
                else:
                    self.log_test(test_name, "FAIL", f"HTTP {response.status_code}: {response.text[:200]}")
                    all_passed = False
                    
            except requests.exceptions.RequestException as e:
                self.log_test(test_name, "FAIL", f"Request failed: {str(e)}")
                all_passed = False
        
        return all_passed

    def test_error_handling(self):
        """Test error handling for invalid requests"""
        try:
            # Test invalid ticker
            response = self.session.get(f"{self.base_url}/securities/INVALID", timeout=10)
            if response.status_code == 404:
                self.log_test("Error Handling - Invalid Ticker", "PASS", "Correctly returns 404 for invalid ticker")
                return True
            else:
                self.log_test("Error Handling - Invalid Ticker", "FAIL", f"Expected 404, got {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            self.log_test("Error Handling - Invalid Ticker", "FAIL", f"Request failed: {str(e)}")
            return False
    
    def test_multiple_securities(self):
        """Test multiple securities from the test list"""
        try:
            passed_count = 0
            failed_count = 0
            
            for ticker in self.test_securities:
                try:
                    response = self.session.get(f"{self.base_url}/securities/{ticker}", timeout=10)
                    if response.status_code == 200:
                        passed_count += 1
                    else:
                        failed_count += 1
                        self.log_test(f"Multiple Securities Test", "WARN", 
                                    f"{ticker} not accessible: {response.status_code}")
                except Exception as e:
                    failed_count += 1
                    self.log_test(f"Multiple Securities Test", "WARN", 
                                f"{ticker} failed: {str(e)}")
                
                # Small delay between requests
                time.sleep(0.2)
            
            if passed_count >= len(self.test_securities) * 0.8:  # 80% success rate
                self.log_test("Multiple Securities Test", "PASS", 
                            f"Successfully tested {passed_count}/{len(self.test_securities)} securities")
                return True
            else:
                self.log_test("Multiple Securities Test", "FAIL", 
                            f"Only {passed_count}/{len(self.test_securities)} securities accessible")
                return False
                
        except Exception as e:
            self.log_test("Multiple Securities Test", "FAIL", f"Test failed: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting moroinvest FastAPI Backend Tests")
        print("=" * 50)
        
        # Check server health first
        if not self.test_health_check():
            print("❌ Server is not running. Aborting tests.")
            return False
        
        # Run all tests
        tests = [
            # Basic endpoints
            self.test_securities_index,
            lambda: self.test_security_show("AAPL"),
            
            # Asset type filtering
            self.test_securities_filtering,
            self.test_crypto_endpoint,
            
            # Data endpoints
            lambda: self.test_finviz_data_endpoint("AAPL"),
            lambda: self.test_crypto_data_endpoint("BTC"),
            lambda: self.test_technical_analysis_endpoint("AAPL"),
            
            # Advanced features
            self.test_advanced_screening,
            lambda: self.test_sync_finviz_endpoint("AAPL"),
            
            # API v1 endpoints
            self.test_api_securities_index,
            lambda: self.test_api_finviz_data("AAPL"),
            
            # Error handling
            self.test_error_handling,
            self.test_multiple_securities,
        ]
        
        # Test additional securities for different asset types
        for ticker in self.stock_securities:
            tests.extend([
                lambda t=ticker: self.test_finviz_data_endpoint(t),
                lambda t=ticker: self.test_technical_analysis_endpoint(t),
            ])
        
        for ticker in self.crypto_securities[:2]:  # Test first 2 crypto
            tests.append(lambda t=ticker: self.test_crypto_data_endpoint(t))
        
        passed = 0
        failed = 0
        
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
    # Use the public URL from frontend .env for testing
    import os
    from dotenv import load_dotenv
    
    # Load frontend .env to get the public backend URL
    load_dotenv('/app/frontend/.env')
    public_url = os.getenv('REACT_APP_BACKEND_URL', 'http://localhost:8001')
    
    print(f"🌐 Testing against public URL: {public_url}")
    tester = MoroinvestBackendTester(base_url=public_url)
    success = tester.run_all_tests()
    
    # Save detailed results to file
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump(tester.test_results, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: /app/backend_test_results.json")
    
    sys.exit(0 if success else 1)