import requests
import sys
import uuid
from datetime import datetime
import json

class NebraAPITester:
    def __init__(self, base_url="https://paranormal-docs-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.episodes_created = []
        self.test_user_email = f"test_user_{uuid.uuid4().hex[:8]}@test.com"

    def log_test(self, name, success, message=""):
        """Log test results"""
        self.tests_run += 1
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}: {message}")
        if success:
            self.tests_passed += 1

    def make_request(self, method, endpoint, data=None, headers=None):
        """Make API request with proper headers"""
        url = f"{self.api_base}/{endpoint}"
        req_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            req_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            req_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=req_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=req_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=req_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=req_headers, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request error: {str(e)}")
            return None

    def test_health_check(self):
        """Test basic API connectivity"""
        response = self.make_request('GET', '')
        if response and response.status_code == 200:
            try:
                data = response.json()
                if data.get('message') == 'Dossiers Nébrya API':
                    self.log_test("API Health Check", True, f"API version: {data.get('version', 'unknown')}")
                    return True
            except:
                pass
        
        self.log_test("API Health Check", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_user_registration(self):
        """Test user registration"""
        data = {
            "name": "Test User",
            "email": self.test_user_email,
            "password": "testpass123"
        }
        
        response = self.make_request('POST', 'auth/register', data)
        if response and response.status_code == 200:
            try:
                result = response.json()
                self.token = result['access_token']
                self.user_id = result['user']['id']
                self.log_test("User Registration", True, f"User created: {result['user']['name']}")
                return True
            except Exception as e:
                self.log_test("User Registration", False, f"Invalid response format: {str(e)}")
        else:
            error_msg = ""
            if response:
                try:
                    error_msg = response.json().get('detail', f"Status: {response.status_code}")
                except:
                    error_msg = f"Status: {response.status_code}"
            self.log_test("User Registration", False, error_msg)
        return False

    def test_user_login(self):
        """Test user login with created account"""
        data = {
            "email": self.test_user_email,
            "password": "testpass123"
        }
        
        response = self.make_request('POST', 'auth/login', data)
        if response and response.status_code == 200:
            try:
                result = response.json()
                self.token = result['access_token']  # Update token
                self.log_test("User Login", True, f"Login successful for: {result['user']['email']}")
                return True
            except Exception as e:
                self.log_test("User Login", False, f"Invalid response format: {str(e)}")
        else:
            error_msg = ""
            if response:
                try:
                    error_msg = response.json().get('detail', f"Status: {response.status_code}")
                except:
                    error_msg = f"Status: {response.status_code}"
            self.log_test("User Login", False, error_msg)
        return False

    def test_get_user_profile(self):
        """Test get authenticated user profile"""
        response = self.make_request('GET', 'auth/me')
        if response and response.status_code == 200:
            try:
                user = response.json()
                if user.get('email') == self.test_user_email:
                    self.log_test("Get User Profile", True, f"Profile loaded for: {user['name']}")
                    return True
                else:
                    self.log_test("Get User Profile", False, "Email mismatch in profile")
            except Exception as e:
                self.log_test("Get User Profile", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get User Profile", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_create_episode(self):
        """Test episode creation"""
        data = {
            "title": "Test Episode - Le Mystère de la Maison Hantée",
            "description": "Test description for paranormal documentary about haunted house with mysterious apparitions and unexplained phenomena.",
            "category": "Lieux Hantés",
            "tone": "mysterieux",
            "duration": "12-15 min",
            "format": "Long"
        }
        
        response = self.make_request('POST', 'episodes', data)
        if response and response.status_code == 200:
            try:
                episode = response.json()
                self.episodes_created.append(episode['id'])
                self.log_test("Create Episode", True, f"Episode created: {episode['title']}")
                return episode['id']
            except Exception as e:
                self.log_test("Create Episode", False, f"Invalid response format: {str(e)}")
        else:
            error_msg = ""
            if response:
                try:
                    error_msg = response.json().get('detail', f"Status: {response.status_code}")
                except:
                    error_msg = f"Status: {response.status_code}"
            self.log_test("Create Episode", False, error_msg)
        return None

    def test_get_episodes(self):
        """Test get all episodes"""
        response = self.make_request('GET', 'episodes')
        if response and response.status_code == 200:
            try:
                episodes = response.json()
                if isinstance(episodes, list):
                    self.log_test("Get All Episodes", True, f"Found {len(episodes)} episodes")
                    return True
                else:
                    self.log_test("Get All Episodes", False, "Response is not a list")
            except Exception as e:
                self.log_test("Get All Episodes", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get All Episodes", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_get_single_episode(self, episode_id):
        """Test get single episode by ID"""
        if not episode_id:
            self.log_test("Get Single Episode", False, "No episode ID provided")
            return False
            
        response = self.make_request('GET', f'episodes/{episode_id}')
        if response and response.status_code == 200:
            try:
                episode = response.json()
                if episode.get('id') == episode_id:
                    self.log_test("Get Single Episode", True, f"Episode retrieved: {episode['title']}")
                    return True
                else:
                    self.log_test("Get Single Episode", False, "Episode ID mismatch")
            except Exception as e:
                self.log_test("Get Single Episode", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get Single Episode", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_update_episode(self, episode_id):
        """Test episode update"""
        if not episode_id:
            self.log_test("Update Episode", False, "No episode ID provided")
            return False
            
        data = {
            "title": "Updated Test Episode - Le Mystère Résolu",
            "status": "draft"
        }
        
        response = self.make_request('PUT', f'episodes/{episode_id}', data)
        if response and response.status_code == 200:
            try:
                episode = response.json()
                if episode.get('title') == data['title']:
                    self.log_test("Update Episode", True, f"Episode updated: {episode['title']}")
                    return True
                else:
                    self.log_test("Update Episode", False, "Update failed - title not changed")
            except Exception as e:
                self.log_test("Update Episode", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Update Episode", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_generate_script(self, episode_id):
        """Test generate script webhook trigger"""
        if not episode_id:
            self.log_test("Generate Script", False, "No episode ID provided")
            return False
            
        response = self.make_request('POST', f'episodes/{episode_id}/generate-script')
        if response and response.status_code == 200:
            try:
                result = response.json()
                if 'message' in result:
                    self.log_test("Generate Script", True, f"Script generation triggered: {result['message']}")
                    return True
            except Exception as e:
                self.log_test("Generate Script", False, f"Invalid response format: {str(e)}")
        else:
            error_msg = ""
            if response:
                try:
                    error_msg = response.json().get('detail', f"Status: {response.status_code}")
                except:
                    error_msg = f"Status: {response.status_code}"
            self.log_test("Generate Script", False, error_msg)
        return False

    def test_launch_production(self, episode_id):
        """Test launch production webhook trigger"""
        if not episode_id:
            self.log_test("Launch Production", False, "No episode ID provided")
            return False
            
        response = self.make_request('POST', f'episodes/{episode_id}/launch-production')
        if response and response.status_code == 200:
            try:
                result = response.json()
                if 'message' in result:
                    self.log_test("Launch Production", True, f"Production launched: {result['message']}")
                    return True
            except Exception as e:
                self.log_test("Launch Production", False, f"Invalid response format: {str(e)}")
        else:
            error_msg = ""
            if response:
                try:
                    error_msg = response.json().get('detail', f"Status: {response.status_code}")
                except:
                    error_msg = f"Status: {response.status_code}"
            self.log_test("Launch Production", False, error_msg)
        return False

    def test_production_update_callback(self, episode_id):
        """Test production update callback (n8n webhook)"""
        if not episode_id:
            self.log_test("Production Update Callback", False, "No episode ID provided")
            return False
            
        data = {
            "episode_id": episode_id,
            "status": "completed",
            "youtube_url": "https://youtube.com/watch?v=test123"
        }
        
        response = self.make_request('POST', 'production-update', data)
        if response and response.status_code == 200:
            try:
                result = response.json()
                if result.get('status') == 'completed':
                    self.log_test("Production Update Callback", True, f"Status updated to: {result['status']}")
                    return True
            except Exception as e:
                self.log_test("Production Update Callback", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Production Update Callback", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_get_settings(self):
        """Test get settings"""
        response = self.make_request('GET', 'settings')
        if response and response.status_code == 200:
            try:
                settings = response.json()
                if 'webhook_url' in settings:
                    self.log_test("Get Settings", True, f"Settings loaded with webhook_url")
                    return True
                else:
                    self.log_test("Get Settings", False, "Settings missing webhook_url field")
            except Exception as e:
                self.log_test("Get Settings", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get Settings", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_update_settings(self):
        """Test update settings"""
        data = {
            "webhook_url": "https://test-n8n.com/webhook/test",
            "webhook_secret": "test-secret-123",
            "test_mode": True
        }
        
        response = self.make_request('PUT', 'settings', data)
        if response and response.status_code == 200:
            try:
                settings = response.json()
                if settings.get('webhook_url') == data['webhook_url']:
                    self.log_test("Update Settings", True, f"Settings updated: {settings['webhook_url']}")
                    return True
                else:
                    self.log_test("Update Settings", False, "Settings not updated properly")
            except Exception as e:
                self.log_test("Update Settings", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Update Settings", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_get_activity_logs(self):
        """Test get activity logs"""
        response = self.make_request('GET', 'activity-logs?limit=5')
        if response and response.status_code == 200:
            try:
                logs = response.json()
                if isinstance(logs, list):
                    self.log_test("Get Activity Logs", True, f"Retrieved {len(logs)} activity logs")
                    return True
                else:
                    self.log_test("Get Activity Logs", False, "Response is not a list")
            except Exception as e:
                self.log_test("Get Activity Logs", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get Activity Logs", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_get_stats(self):
        """Test get stats"""
        response = self.make_request('GET', 'stats')
        if response and response.status_code == 200:
            try:
                stats = response.json()
                required_fields = ['total', 'draft', 'completed', 'in_production']
                if all(field in stats for field in required_fields):
                    self.log_test("Get Stats", True, f"Stats loaded: {stats['total']} total episodes")
                    return True
                else:
                    self.log_test("Get Stats", False, f"Missing required stats fields")
            except Exception as e:
                self.log_test("Get Stats", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Get Stats", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def test_delete_episode(self, episode_id):
        """Test episode deletion"""
        if not episode_id:
            self.log_test("Delete Episode", False, "No episode ID provided")
            return False
            
        response = self.make_request('DELETE', f'episodes/{episode_id}')
        if response and response.status_code == 200:
            try:
                result = response.json()
                if 'message' in result:
                    self.log_test("Delete Episode", True, f"Episode deleted: {result['message']}")
                    return True
            except Exception as e:
                self.log_test("Delete Episode", False, f"Invalid response format: {str(e)}")
        else:
            self.log_test("Delete Episode", False, f"Status: {response.status_code if response else 'No response'}")
        return False

    def run_all_tests(self):
        """Run complete test suite"""
        print(f"\n🚀 Starting Dossiers Nébrya API Tests")
        print(f"📡 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic connectivity
        if not self.test_health_check():
            print("\n❌ API not accessible - stopping tests")
            return False
        
        # Authentication flow
        if not self.test_user_registration():
            print("\n❌ Registration failed - stopping tests")
            return False
            
        if not self.test_user_login():
            print("\n❌ Login failed - stopping tests")
            return False
            
        self.test_get_user_profile()
        
        # Settings (test before episodes to configure webhook)
        self.test_get_settings()
        self.test_update_settings()
        
        # Episode CRUD and workflows
        episode_id = self.test_create_episode()
        self.test_get_episodes()
        
        if episode_id:
            self.test_get_single_episode(episode_id)
            self.test_update_episode(episode_id)
            
            # Test webhook triggers (mocked)
            self.test_generate_script(episode_id)
            self.test_launch_production(episode_id)
            self.test_production_update_callback(episode_id)
            
            # Clean up
            self.test_delete_episode(episode_id)
        
        # Stats and logs
        self.test_get_stats()
        self.test_get_activity_logs()
        
        # Summary
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run) * 100 if self.tests_run > 0 else 0
        print(f"✨ Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} test(s) failed")
            return False

def main():
    """Main test runner"""
    tester = NebraAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())