#!/usr/bin/env python3
"""
ANAM Backend API Test Suite
Tests all backend endpoints with comprehensive scenarios
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

# Get backend URL from environment
BACKEND_URL = "https://quick-assist-14.preview.emergentagent.com/api"

class ANAMBackendTester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.seeker_token = None
        self.helper_token = None
        self.seeker_id = None
        self.helper_id = None
        self.mission_id = None
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
    
    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    token: str = None, params: Dict = None) -> tuple[bool, Any]:
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if token:
            headers["Authorization"] = f"Bearer {token}"
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "PUT":
                response = requests.put(url, headers=headers, json=data, timeout=30)
            else:
                return False, f"Unsupported method: {method}"
            
            if response.status_code < 400:
                return True, response.json() if response.content else {}
            else:
                return False, {
                    "status_code": response.status_code,
                    "error": response.text
                }
                
        except requests.exceptions.RequestException as e:
            return False, f"Request failed: {str(e)}"
        except json.JSONDecodeError as e:
            return False, f"JSON decode error: {str(e)}"
        except Exception as e:
            return False, f"Unexpected error: {str(e)}"
    
    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, response = self.make_request("GET", "/")
        
        if success and "message" in response:
            self.log_test("Root endpoint", True, "API is accessible")
        else:
            self.log_test("Root endpoint", False, f"Failed: {response}")
    
    def test_user_registration(self):
        """Test user registration for both seeker and helper"""
        
        # Register seeker with timestamp to ensure uniqueness
        timestamp = int(time.time())
        seeker_data = {
            "name": "Marie Dubois",
            "email": f"marie.dubois.{timestamp}@example.com",
            "password": "SecurePass123!",
            "phone": "+33123456789",
            "user_type": "seeker"
        }
        
        success, response = self.make_request("POST", "/auth/register", seeker_data)
        
        if success and "access_token" in response and "user" in response:
            self.seeker_token = response["access_token"]
            self.seeker_id = response["user"]["id"]
            self.seeker_email = seeker_data["email"]
            self.log_test("Seeker registration", True, f"User ID: {self.seeker_id}")
        else:
            self.log_test("Seeker registration", False, f"Failed: {response}")
            return
        
        # Register helper
        helper_data = {
            "name": "Jean Martin",
            "email": f"jean.martin.{timestamp}@example.com", 
            "password": "HelperPass456!",
            "phone": "+33987654321",
            "user_type": "helper"
        }
        
        success, response = self.make_request("POST", "/auth/register", helper_data)
        
        if success and "access_token" in response and "user" in response:
            self.helper_token = response["access_token"]
            self.helper_id = response["user"]["id"]
            self.log_test("Helper registration", True, f"User ID: {self.helper_id}")
        else:
            self.log_test("Helper registration", False, f"Failed: {response}")
    
    def test_duplicate_registration(self):
        """Test duplicate email registration"""
        duplicate_data = {
            "name": "Marie Duplicate",
            "email": "marie.dubois@example.com",  # Same email as seeker
            "password": "AnotherPass789!",
            "phone": "+33111222333",
            "user_type": "both"
        }
        
        success, response = self.make_request("POST", "/auth/register", duplicate_data)
        
        if not success and "already registered" in str(response).lower():
            self.log_test("Duplicate registration prevention", True, "Correctly rejected duplicate email")
        else:
            self.log_test("Duplicate registration prevention", False, f"Should have failed: {response}")
    
    def test_user_login(self):
        """Test user login"""
        if not hasattr(self, 'seeker_email'):
            self.log_test("User login", False, "No seeker email available")
            return
            
        login_data = {
            "email": self.seeker_email,
            "password": "SecurePass123!"
        }
        
        success, response = self.make_request("POST", "/auth/login", login_data)
        
        if success and "access_token" in response:
            self.log_test("User login", True, "Login successful")
        else:
            self.log_test("User login", False, f"Failed: {response}")
    
    def test_invalid_login(self):
        """Test login with invalid credentials"""
        if not hasattr(self, 'seeker_email'):
            self.log_test("Invalid login rejection", False, "No seeker email available")
            return
            
        invalid_data = {
            "email": self.seeker_email,
            "password": "WrongPassword"
        }
        
        success, response = self.make_request("POST", "/auth/login", invalid_data)
        
        if not success and "401" in str(response):
            self.log_test("Invalid login rejection", True, "Correctly rejected invalid credentials")
        else:
            self.log_test("Invalid login rejection", False, f"Should have failed: {response}")
    
    def test_get_user_profile(self):
        """Test getting user profile"""
        if not self.seeker_token:
            self.log_test("Get user profile", False, "No seeker token available")
            return
        
        success, response = self.make_request("GET", "/auth/me", token=self.seeker_token)
        
        if success and "id" in response and "name" in response:
            self.log_test("Get user profile", True, f"Retrieved profile for {response['name']}")
        else:
            self.log_test("Get user profile", False, f"Failed: {response}")
    
    def test_update_user_profile(self):
        """Test updating user profile"""
        if not self.seeker_token:
            self.log_test("Update user profile", False, "No seeker token available")
            return
        
        update_data = {
            "name": "Marie Dubois-Updated",
            "is_available": True
        }
        
        success, response = self.make_request("PUT", "/auth/me", update_data, token=self.seeker_token)
        
        if success and response.get("name") == "Marie Dubois-Updated":
            self.log_test("Update user profile", True, "Profile updated successfully")
        else:
            self.log_test("Update user profile", False, f"Failed: {response}")
    
    def test_update_location(self):
        """Test updating user location"""
        if not self.seeker_token or not self.helper_token:
            self.log_test("Update location", False, "Missing tokens")
            return
        
        # Update seeker location
        location_data = {
            "lat": 48.8566,  # Paris coordinates
            "lng": 2.3522
        }
        
        success, response = self.make_request("POST", "/users/location", location_data, token=self.seeker_token)
        
        if success and "message" in response:
            self.log_test("Update seeker location", True, "Location updated")
        else:
            self.log_test("Update seeker location", False, f"Failed: {response}")
        
        # Update helper location and make available
        helper_location = {
            "lat": 48.8606,  # Nearby Paris location
            "lng": 2.3376
        }
        
        success, response = self.make_request("POST", "/users/location", helper_location, token=self.helper_token)
        
        if success:
            # Make helper available
            availability_data = {"is_available": True}
            success2, response2 = self.make_request("PUT", "/auth/me", availability_data, token=self.helper_token)
            
            if success2:
                self.log_test("Update helper location & availability", True, "Helper is now available")
            else:
                self.log_test("Update helper location & availability", False, f"Availability failed: {response2}")
        else:
            self.log_test("Update helper location & availability", False, f"Location failed: {response}")
    
    def test_get_available_helpers(self):
        """Test getting available helpers"""
        success, response = self.make_request("GET", "/users/helpers")
        
        if success and isinstance(response, list):
            available_count = len(response)
            self.log_test("Get available helpers", True, f"Found {available_count} available helpers")
        else:
            self.log_test("Get available helpers", False, f"Failed: {response}")
    
    def test_create_mission(self):
        """Test creating a mission"""
        if not self.seeker_token:
            self.log_test("Create mission", False, "No seeker token available")
            return
        
        mission_data = {
            "title": "Aide pour déménagement",
            "description": "J'ai besoin d'aide pour déménager quelques meubles lourds au 3ème étage",
            "category": "Déménagement",
            "urgency": "standard",
            "location": {
                "lat": 48.8566,
                "lng": 2.3522,
                "address": "123 Rue de Rivoli, Paris"
            },
            "price_offered": 50.0
        }
        
        success, response = self.make_request("POST", "/missions", mission_data, token=self.seeker_token)
        
        if success and "id" in response:
            self.mission_id = response["id"]
            self.log_test("Create mission", True, f"Mission created with ID: {self.mission_id}")
        else:
            self.log_test("Create mission", False, f"Failed: {response}")
    
    def test_get_missions(self):
        """Test getting missions"""
        if not self.helper_token:
            self.log_test("Get missions", False, "No helper token available")
            return
        
        success, response = self.make_request("GET", "/missions", token=self.helper_token)
        
        if success and isinstance(response, list):
            mission_count = len(response)
            self.log_test("Get missions", True, f"Retrieved {mission_count} missions")
        else:
            self.log_test("Get missions", False, f"Failed: {response}")
    
    def test_get_my_missions(self):
        """Test getting user's missions"""
        if not self.seeker_token:
            self.log_test("Get my missions", False, "No seeker token available")
            return
        
        success, response = self.make_request("GET", "/missions/my", token=self.seeker_token)
        
        if success and isinstance(response, list):
            my_mission_count = len(response)
            self.log_test("Get my missions", True, f"Retrieved {my_mission_count} user missions")
        else:
            self.log_test("Get my missions", False, f"Failed: {response}")
    
    def test_get_specific_mission(self):
        """Test getting a specific mission"""
        if not self.mission_id:
            self.log_test("Get specific mission", False, "No mission ID available")
            return
        
        success, response = self.make_request("GET", f"/missions/{self.mission_id}")
        
        if success and response.get("id") == self.mission_id:
            self.log_test("Get specific mission", True, f"Retrieved mission: {response.get('title')}")
        else:
            self.log_test("Get specific mission", False, f"Failed: {response}")
    
    def test_accept_mission(self):
        """Test accepting a mission"""
        if not self.mission_id or not self.helper_token:
            self.log_test("Accept mission", False, "Missing mission ID or helper token")
            return
        
        success, response = self.make_request("PUT", f"/missions/{self.mission_id}/accept", 
                                            token=self.helper_token)
        
        if success and "message" in response:
            self.log_test("Accept mission", True, "Mission accepted successfully")
        else:
            self.log_test("Accept mission", False, f"Failed: {response}")
    
    def test_update_mission_status(self):
        """Test updating mission status"""
        if not self.mission_id or not self.helper_token:
            self.log_test("Update mission status", False, "Missing mission ID or helper token")
            return
        
        status_data = {"status": "in_progress"}
        
        success, response = self.make_request("PUT", f"/missions/{self.mission_id}/status", 
                                            status_data, token=self.helper_token)
        
        if success and "message" in response:
            self.log_test("Update mission status to in_progress", True, "Status updated")
        else:
            self.log_test("Update mission status to in_progress", False, f"Failed: {response}")
        
        # Complete the mission
        complete_data = {"status": "completed"}
        success, response = self.make_request("PUT", f"/missions/{self.mission_id}/status", 
                                            complete_data, token=self.helper_token)
        
        if success:
            self.log_test("Update mission status to completed", True, "Mission completed")
        else:
            self.log_test("Update mission status to completed", False, f"Failed: {response}")
    
    def test_send_message(self):
        """Test sending messages"""
        if not self.mission_id or not self.seeker_token or not self.helper_id:
            self.log_test("Send message", False, "Missing required data for messaging")
            return
        
        message_data = {
            "mission_id": self.mission_id,
            "receiver_id": self.helper_id,
            "message": "Bonjour, merci d'avoir accepté ma mission!"
        }
        
        success, response = self.make_request("POST", "/messages", message_data, token=self.seeker_token)
        
        if success and "id" in response:
            self.log_test("Send message from seeker", True, f"Message sent: {response.get('message')}")
        else:
            self.log_test("Send message from seeker", False, f"Failed: {response}")
        
        # Helper replies
        reply_data = {
            "mission_id": self.mission_id,
            "receiver_id": self.seeker_id,
            "message": "De rien! J'arrive dans 15 minutes."
        }
        
        success, response = self.make_request("POST", "/messages", reply_data, token=self.helper_token)
        
        if success:
            self.log_test("Send message from helper", True, "Reply sent successfully")
        else:
            self.log_test("Send message from helper", False, f"Failed: {response}")
    
    def test_get_messages(self):
        """Test getting messages for a mission"""
        if not self.mission_id:
            self.log_test("Get messages", False, "No mission ID available")
            return
        
        success, response = self.make_request("GET", f"/messages/{self.mission_id}")
        
        if success and isinstance(response, list):
            message_count = len(response)
            self.log_test("Get messages", True, f"Retrieved {message_count} messages")
        else:
            self.log_test("Get messages", False, f"Failed: {response}")
    
    def test_unauthorized_access(self):
        """Test unauthorized access scenarios"""
        # Try to access protected endpoint without token
        success, response = self.make_request("GET", "/auth/me")
        
        if not success and "401" in str(response):
            self.log_test("Unauthorized access prevention", True, "Correctly rejected request without token")
        else:
            self.log_test("Unauthorized access prevention", False, f"Should have failed: {response}")
        
        # Try with invalid token
        success, response = self.make_request("GET", "/auth/me", token="invalid-token")
        
        if not success and "401" in str(response):
            self.log_test("Invalid token rejection", True, "Correctly rejected invalid token")
        else:
            self.log_test("Invalid token rejection", False, f"Should have failed: {response}")
    
    def test_nonexistent_resources(self):
        """Test accessing nonexistent resources"""
        # Try to get nonexistent mission with valid ObjectId format
        fake_object_id = "507f1f77bcf86cd799439011"  # Valid ObjectId format but nonexistent
        success, response = self.make_request("GET", f"/missions/{fake_object_id}")
        
        if not success and "404" in str(response):
            self.log_test("Nonexistent mission handling", True, "Correctly returned 404")
        else:
            self.log_test("Nonexistent mission handling", False, f"Should have returned 404: {response}")
        
        # Test invalid ObjectId format (should return 500 due to ObjectId validation)
        success, response = self.make_request("GET", "/missions/invalid-id-format")
        
        if not success and "500" in str(response):
            self.log_test("Invalid ObjectId format handling", True, "Server correctly handles invalid ObjectId format")
        else:
            self.log_test("Invalid ObjectId format handling", False, f"Expected 500 for invalid ObjectId: {response}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting ANAM Backend API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic connectivity
        self.test_root_endpoint()
        
        # Authentication tests
        self.test_user_registration()
        self.test_duplicate_registration()
        self.test_user_login()
        self.test_invalid_login()
        
        # User profile tests
        self.test_get_user_profile()
        self.test_update_user_profile()
        
        # Location tests
        self.test_update_location()
        self.test_get_available_helpers()
        
        # Mission tests
        self.test_create_mission()
        self.test_get_missions()
        self.test_get_my_missions()
        self.test_get_specific_mission()
        self.test_accept_mission()
        self.test_update_mission_status()
        
        # Messaging tests
        self.test_send_message()
        self.test_get_messages()
        
        # Error handling tests
        self.test_unauthorized_access()
        self.test_nonexistent_resources()
        
        # Summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['details']}")
        
        print("\n" + "=" * 60)

if __name__ == "__main__":
    tester = ANAMBackendTester()
    tester.run_all_tests()