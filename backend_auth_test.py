#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

class AuthenticatedTodoAPITester:
    def __init__(self, base_url="https://modern-checklist.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.created_task_ids = []
        self.auth_token = None
        self.user_data = None
        self.test_users = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {name}")
        if details:
            print(f"   Details: {details}")

    def make_request(self, method: str, endpoint: str, data: Dict[Any, Any] = None, 
                    params: Dict[str, Any] = None, use_auth: bool = True) -> tuple:
        """Make HTTP request with optional authentication"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if use_auth and self.auth_token:
            headers['Authorization'] = f'Bearer {self.auth_token}'
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")

            try:
                response_data = response.json() if response.content else {}
            except:
                response_data = {"raw_response": response.text}

            return response.status_code, response_data

        except Exception as e:
            return 0, {"error": str(e)}

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Dict[Any, Any] = None, params: Dict[str, Any] = None, 
                 use_auth: bool = True) -> tuple:
        """Run a single API test"""
        status_code, response_data = self.make_request(method, endpoint, data, params, use_auth)
        
        success = status_code == expected_status
        details = f"Status: {status_code}, Expected: {expected_status}"
        if not success:
            details += f", Response: {response_data}"
        
        self.log_test(name, success, details)
        return success, response_data, status_code

    def test_api_health(self):
        """Test API health endpoint"""
        print("\n🔍 Testing API Health...")
        success, data, status = self.run_test(
            "API Health Check",
            "GET", 
            "",
            200,
            use_auth=False
        )
        return success

    def test_user_registration(self, email: str, password: str):
        """Test user registration"""
        print(f"\n🔍 Testing User Registration...")
        user_data = {
            "email": email,
            "password": password
        }
        
        success, data, status = self.run_test(
            f"Register User: {email}",
            "POST",
            "auth/register",
            200,
            data=user_data,
            use_auth=False
        )
        
        if success and 'access_token' in data:
            self.test_users.append({
                "email": email,
                "password": password,
                "token": data['access_token'],
                "user_id": data.get('user_id')
            })
            return True, data
        return False, data

    def test_user_login(self, email: str, password: str):
        """Test user login"""
        print(f"\n🔍 Testing User Login...")
        login_data = {
            "email": email,
            "password": password
        }
        
        success, data, status = self.run_test(
            f"Login User: {email}",
            "POST",
            "auth/login",
            200,
            data=login_data,
            use_auth=False
        )
        
        if success and 'access_token' in data:
            self.auth_token = data['access_token']
            self.user_data = {
                "email": data.get('email'),
                "user_id": data.get('user_id')
            }
            return True, data
        return False, data

    def test_get_current_user(self):
        """Test getting current user info"""
        print(f"\n🔍 Testing Get Current User...")
        success, data, status = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        return success, data

    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints"""
        print(f"\n🔍 Testing Unauthorized Access...")
        
        # Test accessing tasks without token
        success1, data1, status1 = self.run_test(
            "Access Tasks Without Auth",
            "GET",
            "tasks",
            401,
            use_auth=False
        )
        
        # Test creating task without token
        success2, data2, status2 = self.run_test(
            "Create Task Without Auth",
            "POST",
            "tasks",
            401,
            data={"title": "Test Task"},
            use_auth=False
        )
        
        return success1 and success2

    def test_create_task(self, task_data: Dict[str, Any]) -> Optional[str]:
        """Test task creation with authentication"""
        print(f"\n🔍 Testing Authenticated Task Creation...")
        success, data, status = self.run_test(
            f"Create Task: {task_data.get('title', 'Unknown')}",
            "POST",
            "tasks",
            200,
            data=task_data
        )
        
        if success and 'id' in data:
            task_id = data['id']
            self.created_task_ids.append(task_id)
            # Verify user_id is set correctly
            if data.get('user_id') == self.user_data.get('user_id'):
                self.log_test("Task User Association", True, f"Task correctly associated with user {self.user_data.get('user_id')}")
            else:
                self.log_test("Task User Association", False, f"Task user_id mismatch: {data.get('user_id')} vs {self.user_data.get('user_id')}")
            return task_id
        return None

    def test_task_types(self):
        """Test different task types (one_time vs regular)"""
        print(f"\n🔍 Testing Task Types...")
        
        # Test one-time task
        one_time_task = {
            "title": "One-time Task",
            "description": "This is a one-time task",
            "task_type": "one_time",
            "priority": "medium",
            "category": "personal"
        }
        
        task_id1 = self.test_create_task(one_time_task)
        
        # Test regular task
        regular_task = {
            "title": "Regular Task",
            "description": "This is a regular recurring task",
            "task_type": "regular",
            "priority": "high",
            "category": "work"
        }
        
        task_id2 = self.test_create_task(regular_task)
        
        return task_id1 is not None and task_id2 is not None

    def test_view_modes(self):
        """Test view mode filtering (daily, weekly, monthly)"""
        print(f"\n🔍 Testing View Mode Filtering...")
        
        # Test daily view
        success1, data1, status1 = self.run_test(
            "Get Daily Tasks",
            "GET",
            "tasks",
            200,
            params={"mode": "daily"}
        )
        
        # Test weekly view
        success2, data2, status2 = self.run_test(
            "Get Weekly Tasks",
            "GET",
            "tasks",
            200,
            params={"mode": "weekly"}
        )
        
        # Test monthly view
        success3, data3, status3 = self.run_test(
            "Get Monthly Tasks",
            "GET",
            "tasks",
            200,
            params={"mode": "monthly"}
        )
        
        return success1 and success2 and success3

    def test_user_isolation(self):
        """Test that users only see their own tasks"""
        print(f"\n🔍 Testing User Isolation...")
        
        # Create a second user
        test_email2 = f"testuser2_{datetime.now().strftime('%H%M%S')}@example.com"
        success, reg_data = self.test_user_registration(test_email2, "TestPass123!")
        
        if not success:
            self.log_test("User Isolation Setup", False, "Could not create second user")
            return False
        
        # Store current user's token
        user1_token = self.auth_token
        user1_tasks = len(self.created_task_ids)
        
        # Login as second user
        user2_token = reg_data['access_token']
        self.auth_token = user2_token
        
        # Get tasks as second user (should be empty)
        success, data, status = self.run_test(
            "Get Tasks as Second User",
            "GET",
            "tasks",
            200
        )
        
        if success:
            user2_task_count = len(data) if isinstance(data, list) else 0
            isolation_success = user2_task_count == 0
            self.log_test("User Task Isolation", isolation_success, 
                         f"User 2 sees {user2_task_count} tasks (should be 0)")
        else:
            isolation_success = False
        
        # Switch back to first user
        self.auth_token = user1_token
        
        return isolation_success

    def test_task_crud_operations(self):
        """Test complete CRUD operations for tasks"""
        print(f"\n🔍 Testing Task CRUD Operations...")
        
        # Create task
        task_data = {
            "title": "CRUD Test Task",
            "description": "Testing CRUD operations",
            "priority": "high",
            "category": "work",
            "task_type": "one_time"
        }
        
        task_id = self.test_create_task(task_data)
        if not task_id:
            return False
        
        # Read task
        success, data, status = self.run_test(
            f"Get Task by ID: {task_id}",
            "GET",
            f"tasks/{task_id}",
            200
        )
        
        if not success:
            return False
        
        # Update task
        update_data = {
            "title": "Updated CRUD Test Task",
            "description": "Updated description",
            "priority": "low"
        }
        
        success, data, status = self.run_test(
            f"Update Task: {task_id}",
            "PUT",
            f"tasks/{task_id}",
            200,
            data=update_data
        )
        
        if not success:
            return False
        
        # Toggle completion
        success, data, status = self.run_test(
            f"Toggle Task Completion: {task_id}",
            "POST",
            f"tasks/{task_id}/toggle",
            200
        )
        
        if not success:
            return False
        
        # Delete task
        success, data, status = self.run_test(
            f"Delete Task: {task_id}",
            "DELETE",
            f"tasks/{task_id}",
            200
        )
        
        # Remove from our tracking list
        if task_id in self.created_task_ids:
            self.created_task_ids.remove(task_id)
        
        return success

    def test_invalid_credentials(self):
        """Test login with invalid credentials"""
        print(f"\n🔍 Testing Invalid Credentials...")
        
        # Test with wrong password
        success1, data1, status1 = self.run_test(
            "Login with Wrong Password",
            "POST",
            "auth/login",
            401,
            data={"email": "test@example.com", "password": "wrongpassword"},
            use_auth=False
        )
        
        # Test with non-existent email
        success2, data2, status2 = self.run_test(
            "Login with Non-existent Email",
            "POST",
            "auth/login",
            401,
            data={"email": "nonexistent@example.com", "password": "password"},
            use_auth=False
        )
        
        return success1 and success2

    def test_duplicate_registration(self, email: str):
        """Test registering with already existing email"""
        print(f"\n🔍 Testing Duplicate Registration...")
        
        success, data, status = self.run_test(
            f"Duplicate Registration: {email}",
            "POST",
            "auth/register",
            400,
            data={"email": email, "password": "AnotherPass123!"},
            use_auth=False
        )
        
        return success

    def run_comprehensive_tests(self):
        """Run all authentication and task tests"""
        print("🚀 Starting Comprehensive Authenticated Todo API Tests")
        print("=" * 60)
        
        # Test 1: API Health
        if not self.test_api_health():
            print("❌ API Health check failed. Stopping tests.")
            return False
        
        # Test 2: User Registration
        test_email = f"testuser_{datetime.now().strftime('%H%M%S')}@example.com"
        success, reg_data = self.test_user_registration(test_email, "TestPass123!")
        if not success:
            print("❌ User registration failed. Stopping tests.")
            return False
        
        # Test 3: User Login
        success, login_data = self.test_user_login(test_email, "TestPass123!")
        if not success:
            print("❌ User login failed. Stopping tests.")
            return False
        
        # Test 4: Get Current User
        self.test_get_current_user()
        
        # Test 5: Test unauthorized access
        self.test_unauthorized_access()
        
        # Test 6: Test invalid credentials
        self.test_invalid_credentials()
        
        # Test 7: Test duplicate registration
        self.test_duplicate_registration(test_email)
        
        # Test 8: Test task types
        self.test_task_types()
        
        # Test 9: Test view modes
        self.test_view_modes()
        
        # Test 10: Test CRUD operations
        self.test_task_crud_operations()
        
        # Test 11: Test user isolation
        self.test_user_isolation()
        
        # Test 12: Create additional test tasks
        test_tasks = [
            {
                "title": "High Priority Work Task",
                "description": "Important work task",
                "priority": "high",
                "category": "work",
                "task_type": "regular"
            },
            {
                "title": "Personal Shopping",
                "description": "Buy groceries",
                "priority": "medium",
                "category": "shopping",
                "task_type": "one_time"
            }
        ]
        
        for task_data in test_tasks:
            self.test_create_task(task_data)
        
        # Test 13: Get all tasks (should show user's tasks only)
        success, data, status = self.run_test(
            "Get All User Tasks",
            "GET",
            "tasks",
            200
        )
        
        if success:
            task_count = len(data) if isinstance(data, list) else 0
            self.log_test("User Task Count", task_count > 0, f"User has {task_count} tasks")
        
        # Cleanup: Delete created tasks
        print(f"\n🧹 Cleaning up {len(self.created_task_ids)} created tasks...")
        for task_id in self.created_task_ids.copy():
            success, data, status = self.run_test(
                f"Cleanup Task: {task_id}",
                "DELETE",
                f"tasks/{task_id}",
                200
            )
        
        return True

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 AUTHENTICATED TODO API TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        # Show failed tests
        failed_tests = [test for test in self.test_results if not test['success']]
        if failed_tests:
            print(f"\n❌ FAILED TESTS ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  • {test['test_name']}: {test['details']}")
        else:
            print(f"\n✅ ALL TESTS PASSED!")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    print("🔧 Enhanced Todo App Backend API Testing (With Authentication)")
    print("Using public endpoint: https://modern-checklist.preview.emergentagent.com")
    
    tester = AuthenticatedTodoAPITester()
    
    try:
        success = tester.run_comprehensive_tests()
        all_passed = tester.print_summary()
        
        # Save detailed results
        results_data = {
            'summary': {
                'total_tests': tester.tests_run,
                'passed_tests': tester.tests_passed,
                'failed_tests': tester.tests_run - tester.tests_passed,
                'success_rate': (tester.tests_passed/tester.tests_run*100) if tester.tests_run > 0 else 0,
                'timestamp': datetime.now().isoformat(),
                'test_type': 'authenticated_backend_api'
            },
            'detailed_results': tester.test_results,
            'created_users': len(tester.test_users),
            'authentication_features_tested': [
                'user_registration',
                'user_login', 
                'jwt_token_authentication',
                'user_isolation',
                'unauthorized_access_prevention',
                'invalid_credentials_handling'
            ],
            'task_features_tested': [
                'task_types_one_time_and_regular',
                'view_modes_daily_weekly_monthly',
                'authenticated_crud_operations',
                'user_specific_task_filtering',
                'task_completion_toggle',
                'priority_and_category_support'
            ]
        }
        
        with open('/app/backend_auth_test_results.json', 'w') as f:
            json.dump(results_data, f, indent=2)
        
        print(f"\n📄 Detailed results saved to: /app/backend_auth_test_results.json")
        
        return 0 if all_passed else 1
        
    except Exception as e:
        print(f"❌ Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())