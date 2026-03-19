"""
Dossiers Nébrya - Backend API & FFmpeg Tests
Tests the P0 fix for ffmpeg/ffprobe installation and API endpoints

Modules tested:
- Auth endpoints (register, login, me)
- Episodes CRUD operations
- Production status endpoint
- FFmpeg availability (critical P0 fix)
- video_assembly.py functions
"""

import pytest
import requests
import subprocess
import shutil
import sys
import os

# Get API URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    pytest.skip("REACT_APP_BACKEND_URL not set", allow_module_level=True)

# Test credentials
TEST_EMAIL = "test@nebrya.com"
TEST_PASSWORD = "Test1234!"
TEST_NAME = "Test User"


class TestFFmpegAvailability:
    """P0 FIX: Verify ffmpeg/ffprobe are installed and available"""
    
    def test_ffmpeg_installed(self):
        """Verify ffmpeg binary is available in PATH"""
        ffmpeg_path = shutil.which("ffmpeg")
        assert ffmpeg_path is not None, "ffmpeg not found in PATH"
        print(f"✓ ffmpeg found at: {ffmpeg_path}")
    
    def test_ffprobe_installed(self):
        """Verify ffprobe binary is available in PATH"""
        ffprobe_path = shutil.which("ffprobe")
        assert ffprobe_path is not None, "ffprobe not found in PATH"
        print(f"✓ ffprobe found at: {ffprobe_path}")
    
    def test_ffmpeg_version_command(self):
        """Verify ffmpeg can run -version command"""
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        assert result.returncode == 0, f"ffmpeg -version failed: {result.stderr}"
        assert "ffmpeg version" in result.stdout, "Unexpected ffmpeg output"
        print(f"✓ ffmpeg version: {result.stdout.split(chr(10))[0]}")
    
    def test_ffprobe_version_command(self):
        """Verify ffprobe can run -version command"""
        result = subprocess.run(["ffprobe", "-version"], capture_output=True, text=True)
        assert result.returncode == 0, f"ffprobe -version failed: {result.stderr}"
        assert "ffprobe version" in result.stdout, "Unexpected ffprobe output"
        print(f"✓ ffprobe version: {result.stdout.split(chr(10))[0]}")


class TestVideoAssemblyModule:
    """Test video_assembly.py module - critical functions"""
    
    def test_ensure_ffmpeg_function(self):
        """Test _ensure_ffmpeg() guard function"""
        # Import the module - this should work if server is running
        sys.path.insert(0, '/app/backend')
        try:
            from services.video_assembly import _ensure_ffmpeg
            # Should not raise any exception
            _ensure_ffmpeg()
            print("✓ _ensure_ffmpeg() executed without errors")
        except ImportError as e:
            pytest.skip(f"Cannot import video_assembly: {e}")
        except RuntimeError as e:
            pytest.fail(f"_ensure_ffmpeg() raised RuntimeError: {e}")
    
    def test_get_audio_duration_exists(self):
        """Test that get_audio_duration function exists and is importable"""
        sys.path.insert(0, '/app/backend')
        try:
            from services.video_assembly import get_audio_duration
            assert callable(get_audio_duration), "get_audio_duration is not callable"
            print("✓ get_audio_duration function is importable")
        except ImportError as e:
            pytest.skip(f"Cannot import get_audio_duration: {e}")


class TestAPIHealth:
    """Basic API health and root endpoint tests"""
    
    def test_api_root(self):
        """Test API root endpoint returns version info"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Dossiers Nébrya" in data["message"]
        print(f"✓ API root: {data}")


class TestAuthEndpoints:
    """Authentication endpoint tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        return requests.Session()
    
    def test_register_new_user(self, session):
        """Test user registration - may fail if user exists"""
        import uuid
        unique_email = f"test_{uuid.uuid4().hex[:8]}@nebrya.com"
        response = session.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": TEST_PASSWORD,
            "name": "Test User Pytest"
        })
        # May be 400 if user exists, 200 if new
        assert response.status_code in [200, 400], f"Unexpected status: {response.status_code}"
        if response.status_code == 200:
            data = response.json()
            assert "access_token" in data
            assert "user" in data
            print(f"✓ User registered: {unique_email}")
        else:
            print(f"✓ Registration returned 400 (user may exist): {response.json()}")
    
    def test_login_existing_user(self, session):
        """Test login with existing credentials"""
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"✓ Login successful for: {TEST_EMAIL}")
    
    def test_login_invalid_credentials(self, session):
        """Test login with wrong password"""
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": "wrongpassword"
        })
        assert response.status_code == 401, f"Expected 401, got: {response.status_code}"
        print("✓ Login correctly rejected invalid credentials")


class TestEpisodesCRUD:
    """Episodes CRUD operations tests"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        pytest.skip("Cannot authenticate for episode tests")
    
    @pytest.fixture(scope="class")
    def test_episode_id(self, auth_headers):
        """Create test episode and return its ID"""
        response = requests.post(f"{BASE_URL}/api/episodes", 
            headers=auth_headers,
            json={
                "title": "TEST_Pytest_Episode",
                "description": "Test episode created by pytest",
                "category": "Fantômes",
                "tone": "Mystérieux",
                "duration": "12-15 min",
                "format": "Long"
            }
        )
        if response.status_code == 200:
            return response.json()["id"]
        pytest.skip(f"Cannot create test episode: {response.text}")
    
    def test_get_episodes_list(self, auth_headers):
        """Test GET /api/episodes - list all episodes"""
        response = requests.get(f"{BASE_URL}/api/episodes", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} episodes")
    
    def test_get_single_episode(self, auth_headers, test_episode_id):
        """Test GET /api/episodes/{id} - get specific episode"""
        response = requests.get(f"{BASE_URL}/api/episodes/{test_episode_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_episode_id
        assert "title" in data
        assert "status" in data
        print(f"✓ Got episode: {data['title']}")
    
    def test_update_episode(self, auth_headers, test_episode_id):
        """Test PUT /api/episodes/{id} - update episode"""
        response = requests.put(f"{BASE_URL}/api/episodes/{test_episode_id}",
            headers=auth_headers,
            json={"title": "TEST_Updated_Episode"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "TEST_Updated_Episode"
        print(f"✓ Episode updated: {data['title']}")
    
    def test_get_episode_not_found(self, auth_headers):
        """Test GET /api/episodes/{id} - 404 for non-existent episode"""
        response = requests.get(f"{BASE_URL}/api/episodes/non-existent-id", headers=auth_headers)
        assert response.status_code == 404
        print("✓ Correctly returned 404 for non-existent episode")


class TestProductionStatus:
    """Production status endpoint tests"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        pytest.skip("Cannot authenticate")
    
    @pytest.fixture(scope="class")
    def test_episode_id(self, auth_headers):
        """Create test episode for production status tests"""
        response = requests.post(f"{BASE_URL}/api/episodes", 
            headers=auth_headers,
            json={
                "title": "TEST_Production_Status_Episode",
                "description": "Test for production status",
                "category": "Cryptides",
                "tone": "Documentaire",
                "duration": "5-7 min",
                "format": "Court"
            }
        )
        if response.status_code == 200:
            return response.json()["id"]
        pytest.skip("Cannot create test episode")
    
    def test_get_production_status(self, auth_headers, test_episode_id):
        """Test GET /api/episodes/{id}/production-status"""
        response = requests.get(
            f"{BASE_URL}/api/episodes/{test_episode_id}/production-status",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "progress" in data
        assert "current_step" in data
        print(f"✓ Production status: {data['status']}, progress: {data['progress']}%")
    
    def test_production_status_not_found(self, auth_headers):
        """Test production status for non-existent episode"""
        response = requests.get(
            f"{BASE_URL}/api/episodes/non-existent-id/production-status",
            headers=auth_headers
        )
        assert response.status_code == 404
        print("✓ Correctly returned 404 for non-existent episode production status")


class TestAdditionalEndpoints:
    """Test settings, stats, and activity logs endpoints"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        pytest.skip("Cannot authenticate")
    
    def test_get_auth_me(self, auth_headers):
        """Test GET /api/auth/me - get current user"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "email" in data
        assert data["email"] == TEST_EMAIL
        print(f"✓ Current user: {data['email']}")
    
    def test_get_settings(self, auth_headers):
        """Test GET /api/settings"""
        response = requests.get(f"{BASE_URL}/api/settings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "test_mode" in data
        print(f"✓ Settings retrieved, test_mode: {data['test_mode']}")
    
    def test_get_stats(self, auth_headers):
        """Test GET /api/stats"""
        response = requests.get(f"{BASE_URL}/api/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "draft" in data
        print(f"✓ Stats: total={data['total']}, draft={data['draft']}")
    
    def test_get_activity_logs(self, auth_headers):
        """Test GET /api/activity-logs"""
        response = requests.get(f"{BASE_URL}/api/activity-logs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Activity logs: {len(data)} entries")


class TestCleanup:
    """Cleanup test data"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        pytest.skip("Cannot authenticate")
    
    def test_cleanup_test_episodes(self, auth_headers):
        """Delete TEST_ prefixed episodes"""
        response = requests.get(f"{BASE_URL}/api/episodes", headers=auth_headers)
        if response.status_code == 200:
            episodes = response.json()
            deleted_count = 0
            for ep in episodes:
                if ep["title"].startswith("TEST_"):
                    del_response = requests.delete(
                        f"{BASE_URL}/api/episodes/{ep['id']}",
                        headers=auth_headers
                    )
                    if del_response.status_code == 200:
                        deleted_count += 1
            print(f"✓ Cleaned up {deleted_count} test episodes")
