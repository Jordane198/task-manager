#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, List

class TodoAPITester:
    def __init__(self, base_url="https://modern-checklist.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.created_task_ids = []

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

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Dict[Any, Any] = None, params: Dict[str, Any] = None) -> tuple:
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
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

            success = response.status_code == expected_status
            
            try:
                response_data = response.json() if response.content else {}
            except:
                response_data = {"raw_response": response.text}

            details = f"Status: {response.status_code}, Expected: {expected_status}"
            if not success:
                details += f", Response: {response_data}"
            
            self.log_test(name, success, details)
            return success, response_data, response.status_code

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}, 0

    def test_api_health(self):
        """Test API health endpoint"""
        print("\n🔍 Testing API Health...")
        success, data, status = self.run_test(
            "API Health Check",
            "GET", 
            "",
            200
        )
        return success

    def test_create_task(self, task_data: Dict[str, Any]) -> str:
        """Test task creation"""
        print(f"\n🔍 Testing Task Creation...")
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
            return task_id
        return None

    def test_get_all_tasks(self):
        """Test getting all tasks"""
        print(f"\n🔍 Testing Get All Tasks...")
        success, data, status = self.run_test(
            "Get All Tasks",
            "GET",
            "tasks",
            200
        )
        
        if success:
            task_count = len(data) if isinstance(data, list) else 0
            self.log_test("Task List Structure", isinstance(data, list), 
                         f"Returned {task_count} tasks")
        
        return success, data

    def test_get_task_by_id(self, task_id: str):
        """Test getting a specific task"""
        print(f"\n🔍 Testing Get Task by ID...")
        success, data, status = self.run_test(
            f"Get Task by ID: {task_id}",
            "GET",
            f"tasks/{task_id}",
            200
        )
        return success, data

    def test_update_task(self, task_id: str, update_data: Dict[str, Any]):
        """Test task update"""
        print(f"\n🔍 Testing Task Update...")
        success, data, status = self.run_test(
            f"Update Task: {task_id}",
            "PUT",
            f"tasks/{task_id}",
            200,
            data=update_data
        )
        return success, data

    def test_toggle_task_completion(self, task_id: str):
        """Test task completion toggle"""
        print(f"\n🔍 Testing Task Toggle...")
        success, data, status = self.run_test(
            f"Toggle Task Completion: {task_id}",
            "POST",
            f"tasks/{task_id}/toggle",
            200
        )
        return success, data

    def test_delete_task(self, task_id: str):
        """Test task deletion"""
        print(f"\n🔍 Testing Task Deletion...")
        success, data, status = self.run_test(
            f"Delete Task: {task_id}",
            "DELETE",
            f"tasks/{task_id}",
            200
        )
        return success

    def test_task_filtering(self):
        """Test task filtering functionality"""
        print(f"\n🔍 Testing Task Filtering...")
        
        # Test filter by completed status
        success1, data1, status1 = self.run_test(
            "Filter Active Tasks",
            "GET",
            "tasks",
            200,
            params={"completed": "false"}
        )
        
        success2, data2, status2 = self.run_test(
            "Filter Completed Tasks", 
            "GET",
            "tasks",
            200,
            params={"completed": "true"}
        )
        
        # Test filter by priority
        success3, data3, status3 = self.run_test(
            "Filter High Priority Tasks",
            "GET", 
            "tasks",
            200,
            params={"priority": "high"}
        )
        
        # Test filter by category
        success4, data4, status4 = self.run_test(
            "Filter Work Category Tasks",
            "GET",
            "tasks", 
            200,
            params={"category": "work"}
        )
        
        return all([success1, success2, success3, success4])

    def test_error_handling(self):
        """Test error handling scenarios"""
        print(f"\n🔍 Testing Error Handling...")
        
        # Test getting non-existent task
        success1, data1, status1 = self.run_test(
            "Get Non-existent Task",
            "GET",
            "tasks/non-existent-id",
            404
        )
        
        # Test updating non-existent task
        success2, data2, status2 = self.run_test(
            "Update Non-existent Task",
            "PUT",
            "tasks/non-existent-id",
            404,
            data={"title": "Updated"}
        )
        
        # Test deleting non-existent task
        success3, data3, status3 = self.run_test(
            "Delete Non-existent Task",
            "DELETE",
            "tasks/non-existent-id",
            404
        )
        
        # Test creating task with invalid data
        success4, data4, status4 = self.run_test(
            "Create Task with Empty Title",
            "POST",
            "tasks",
            422,  # Validation error
            data={"title": "", "description": "Test"}
        )
        
        return all([success1, success2, success3, success4])

    def run_comprehensive_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Comprehensive Todo API Tests")
        print("=" * 50)
        
        # Test 1: API Health
        if not self.test_api_health():
            print("❌ API Health check failed. Stopping tests.")
            return False
        
        # Test 2: Create test tasks
        test_tasks = [
            {
                "title": "Test Task 1",
                "description": "First test task",
                "priority": "high",
                "category": "work"
            },
            {
                "title": "Test Task 2", 
                "description": "Second test task",
                "priority": "medium",
                "category": "personal"
            },
            {
                "title": "Test Task 3",
                "description": "Third test task",
                "priority": "low",
                "category": "shopping"
            }
        ]
        
        created_tasks = []
        for task_data in test_tasks:
            task_id = self.test_create_task(task_data)
            if task_id:
                created_tasks.append(task_id)
        
        if not created_tasks:
            print("❌ No tasks could be created. Stopping tests.")
            return False
        
        # Test 3: Get all tasks
        success, all_tasks = self.test_get_all_tasks()
        if not success:
            print("❌ Could not retrieve tasks.")
            return False
        
        # Test 4: Get individual tasks
        for task_id in created_tasks[:2]:  # Test first 2 tasks
            self.test_get_task_by_id(task_id)
        
        # Test 5: Update task
        if created_tasks:
            self.test_update_task(created_tasks[0], {
                "title": "Updated Test Task",
                "description": "Updated description",
                "priority": "low"
            })
        
        # Test 6: Toggle task completion
        if len(created_tasks) >= 2:
            self.test_toggle_task_completion(created_tasks[1])
        
        # Test 7: Task filtering
        self.test_task_filtering()
        
        # Test 8: Error handling
        self.test_error_handling()
        
        # Test 9: Delete tasks (cleanup)
        for task_id in created_tasks:
            self.test_delete_task(task_id)
        
        return True

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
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
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    print("🔧 Todo App Backend API Testing")
    print("Using public endpoint: https://modern-checklist.preview.emergentagent.com")
    
    tester = TodoAPITester()
    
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
                'timestamp': datetime.now().isoformat()
            },
            'detailed_results': tester.test_results
        }
        
        with open('/app/backend_test_results.json', 'w') as f:
            json.dump(results_data, f, indent=2)
        
        return 0 if all_passed else 1
        
    except Exception as e:
        print(f"❌ Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())