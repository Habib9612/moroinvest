#!/usr/bin/env python3
"""
Final comprehensive test of the moroinvest platform
Tests both FastAPI backend and React frontend functionality
"""

import requests
import json
import time
from datetime import datetime

class MoroinvestFinalTest:
    def __init__(self):
        self.backend_url = "http://localhost:8001"
        self.frontend_url = "http://localhost:3000"
        self.results = []
        
    def log_result(self, test_name, status, details=""):
        """Log test result"""
        result = {
            "test": test_name,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.results.append(result)
        status_symbol = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_symbol} {test_name}: {details}")
        
    def test_backend_health(self):
        """Test backend health and basic functionality"""
        print("\n🔧 Testing Backend Health...")
        
        try:
            # Health check
            response = requests.get(f"{self.backend_url}/up", timeout=10)
            if response.status_code == 200:
                self.log_result("Backend Health", "PASS", "Backend is healthy")
            else:
                self.log_result("Backend Health", "FAIL", f"HTTP {response.status_code}")
                return False
                
            # Test securities endpoint
            response = requests.get(f"{self.backend_url}/securities", timeout=10)
            if response.status_code == 200:
                securities = response.json()
                self.log_result("Securities API", "PASS", f"Retrieved {len(securities)} securities")
            else:
                self.log_result("Securities API", "FAIL", f"HTTP {response.status_code}")
                return False
                
            return True
            
        except Exception as e:
            self.log_result("Backend Health", "FAIL", f"Error: {str(e)}")
            return False
    
    def test_multi_asset_support(self):
        """Test multi-asset support (stocks, crypto, ETFs)"""
        print("\n📊 Testing Multi-Asset Support...")
        
        asset_types = ["stock", "crypto", "etf"]
        
        for asset_type in asset_types:
            try:
                response = requests.get(f"{self.backend_url}/securities?asset_type={asset_type}", timeout=10)
                if response.status_code == 200:
                    securities = response.json()
                    self.log_result(f"{asset_type.title()} Support", "PASS", f"Found {len(securities)} {asset_type} securities")
                else:
                    self.log_result(f"{asset_type.title()} Support", "FAIL", f"HTTP {response.status_code}")
            except Exception as e:
                self.log_result(f"{asset_type.title()} Support", "FAIL", f"Error: {str(e)}")
    
    def test_data_integration(self):
        """Test data integration features"""
        print("\n🔗 Testing Data Integration...")
        
        # Test Finviz data
        try:
            response = requests.get(f"{self.backend_url}/securities/AAPL/finviz_data", timeout=30)
            if response.status_code == 200:
                data = response.json()
                price = data.get('stock', {}).get('price', 'N/A')
                self.log_result("Finviz Integration", "PASS", f"Retrieved stock data, price: {price}")
            else:
                self.log_result("Finviz Integration", "FAIL", f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("Finviz Integration", "FAIL", f"Error: {str(e)}")
        
        # Test crypto data
        try:
            response = requests.get(f"{self.backend_url}/securities/BTC/crypto_data", timeout=30)
            if response.status_code == 200:
                data = response.json()
                self.log_result("Crypto Integration", "PASS", "Retrieved crypto data")
            else:
                self.log_result("Crypto Integration", "FAIL", f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("Crypto Integration", "FAIL", f"Error: {str(e)}")
    
    def test_technical_analysis(self):
        """Test technical analysis features"""
        print("\n📈 Testing Technical Analysis...")
        
        try:
            response = requests.get(f"{self.backend_url}/securities/AAPL/technical_analysis", timeout=30)
            if response.status_code == 200:
                data = response.json()
                indicators = []
                if data.get('sma_20'): indicators.append('SMA-20')
                if data.get('sma_50'): indicators.append('SMA-50')
                if data.get('rsi'): indicators.append('RSI')
                if data.get('bollinger_upper'): indicators.append('Bollinger')
                
                self.log_result("Technical Analysis", "PASS", f"Indicators: {', '.join(indicators)}")
            else:
                self.log_result("Technical Analysis", "WARN", f"HTTP {response.status_code} - No price history")
        except Exception as e:
            self.log_result("Technical Analysis", "FAIL", f"Error: {str(e)}")
    
    def test_advanced_screening(self):
        """Test advanced screening features"""
        print("\n🔍 Testing Advanced Screening...")
        
        screening_tests = [
            ("", "Basic screening"),
            ("?asset_type=stock", "Stock screening"),
            ("?asset_type=crypto", "Crypto screening"),
            ("?sector=Technology", "Sector screening"),
        ]
        
        for params, description in screening_tests:
            try:
                response = requests.get(f"{self.backend_url}/screening{params}", timeout=30)
                if response.status_code == 200:
                    results = response.json()
                    self.log_result(f"Screening - {description}", "PASS", f"Found {len(results)} results")
                else:
                    self.log_result(f"Screening - {description}", "FAIL", f"HTTP {response.status_code}")
            except Exception as e:
                self.log_result(f"Screening - {description}", "FAIL", f"Error: {str(e)}")
    
    def test_frontend_health(self):
        """Test frontend health"""
        print("\n🖥️ Testing Frontend Health...")
        
        try:
            response = requests.get(self.frontend_url, timeout=10)
            if response.status_code == 200:
                content = response.text
                if "moroinvest" in content and "Professional Investment Analysis" in content:
                    self.log_result("Frontend Health", "PASS", "Frontend is serving correctly")
                else:
                    self.log_result("Frontend Health", "FAIL", "Frontend content not as expected")
            else:
                self.log_result("Frontend Health", "FAIL", f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("Frontend Health", "FAIL", f"Error: {str(e)}")
    
    def test_api_compatibility(self):
        """Test API v1 compatibility"""
        print("\n🔄 Testing API Compatibility...")
        
        try:
            response = requests.get(f"{self.backend_url}/api/v1/securities", timeout=10)
            if response.status_code == 200:
                securities = response.json()
                self.log_result("API v1 Compatibility", "PASS", f"v1 API returned {len(securities)} securities")
            else:
                self.log_result("API v1 Compatibility", "FAIL", f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("API v1 Compatibility", "FAIL", f"Error: {str(e)}")
    
    def test_data_sync(self):
        """Test data synchronization"""
        print("\n🔄 Testing Data Sync...")
        
        try:
            response = requests.post(f"{self.backend_url}/securities/AAPL/sync_finviz", timeout=30)
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    self.log_result("Data Sync", "PASS", "Successfully synced Finviz data")
                else:
                    self.log_result("Data Sync", "FAIL", "Sync reported failure")
            else:
                self.log_result("Data Sync", "FAIL", f"HTTP {response.status_code}")
        except Exception as e:
            self.log_result("Data Sync", "FAIL", f"Error: {str(e)}")
    
    def generate_report(self):
        """Generate final test report"""
        print("\n" + "="*60)
        print("📊 MOROINVEST PLATFORM TEST REPORT")
        print("="*60)
        
        passed = len([r for r in self.results if r['status'] == 'PASS'])
        failed = len([r for r in self.results if r['status'] == 'FAIL'])
        warned = len([r for r in self.results if r['status'] == 'WARN'])
        total = len(self.results)
        
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"⚠️  Warnings: {warned}")
        print(f"📝 Total Tests: {total}")
        
        if failed > 0:
            print(f"\n❌ Failed Tests:")
            for result in self.results:
                if result['status'] == 'FAIL':
                    print(f"   - {result['test']}: {result['details']}")
        
        if warned > 0:
            print(f"\n⚠️  Warnings:")
            for result in self.results:
                if result['status'] == 'WARN':
                    print(f"   - {result['test']}: {result['details']}")
        
        # Calculate success rate
        success_rate = (passed / total) * 100 if total > 0 else 0
        print(f"\n📈 Success Rate: {success_rate:.1f}%")
        
        # Overall status
        if failed == 0:
            print("\n🎉 ALL TESTS PASSED! Platform is fully operational.")
        elif failed <= 2:
            print(f"\n⚠️  Minor issues detected. {failed} tests failed.")
        else:
            print(f"\n❌ Major issues detected. {failed} tests failed.")
        
        # Save detailed report
        with open('/app/final_test_report.json', 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'passed': passed,
                    'failed': failed,
                    'warned': warned,
                    'total': total,
                    'success_rate': success_rate
                },
                'results': self.results
            }, f, indent=2)
        
        print(f"\n📄 Detailed report saved to: /app/final_test_report.json")
        
        return failed == 0
    
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting moroinvest Platform Final Test")
        print("=" * 60)
        
        # Run all test suites
        self.test_backend_health()
        self.test_multi_asset_support()
        self.test_data_integration()
        self.test_technical_analysis()
        self.test_advanced_screening()
        self.test_frontend_health()
        self.test_api_compatibility()
        self.test_data_sync()
        
        # Generate final report
        return self.generate_report()

if __name__ == "__main__":
    tester = MoroinvestFinalTest()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎯 Platform is production-ready!")
    else:
        print("\n🔧 Platform needs attention before production.")