"""
Backend API Tests for Dossiers Nebrya
Tests authentication, episodes CRUD, and production status endpoints
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "test@nebrya.com"
TEST_PASSWORD = "Test1234!"


class TestAPIHealth:
    """Basic API health checks"""
    
    def test_api_root(self):
        """API root should return version info"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Dossiers" in data["message"] or "Nébrya" in data["message"]
        print(f"✓ API root: {data}")


class TestAuthentication:
    """Authentication endpoint tests"""
    
    def test_login_success(self):
        """Login with valid credentials should return token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"✓ Login successful for {TEST_EMAIL}")
        return data["access_token"]
    
    def test_login_invalid_credentials(self):
        """Login with invalid credentials should return 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        print(f"✓ Invalid login correctly rejected")
    
    def test_get_current_user(self):
        """GET /api/auth/me should return current user"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["access_token"]
        
        # Get current user
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == TEST_EMAIL
        print(f"✓ Current user retrieved: {data['name']}")


class TestEpisodes:
    """Episode CRUD tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_get_episodes_list(self, auth_token):
        """GET /api/episodes should return list"""
        response = requests.get(
            f"{BASE_URL}/api/episodes",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Episodes list retrieved: {len(data)} episodes")
    
    def test_create_episode(self, auth_token):
        """POST /api/episodes should create new episode"""
        response = requests.post(
            f"{BASE_URL}/api/episodes",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "title": "TEST_Episode_Video_Assembly",
                "description": "Test episode for video assembly testing",
                "category": "Paranormal",
                "tone": "Mystérieux",
                "duration": "12-15 min",
                "format": "Long"
            }
        )
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        assert data["title"] == "TEST_Episode_Video_Assembly"
        assert "id" in data
        print(f"✓ Episode created: {data['id']}")
        return data["id"]
    
    def test_get_episode_by_id(self, auth_token):
        """GET /api/episodes/{id} should return episode"""
        # First create an episode
        create_response = requests.post(
            f"{BASE_URL}/api/episodes",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "title": "TEST_Get_By_ID",
                "description": "Test",
                "category": "Paranormal",
                "tone": "Mystérieux",
                "duration": "5-8 min",
                "format": "Court"
            }
        )
        episode_id = create_response.json()["id"]
        
        # Get by ID
        response = requests.get(
            f"{BASE_URL}/api/episodes/{episode_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == episode_id
        print(f"✓ Episode retrieved by ID: {episode_id}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/episodes/{episode_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    def test_production_status_endpoint(self, auth_token):
        """GET /api/episodes/{id}/production-status should return status"""
        # First create an episode
        create_response = requests.post(
            f"{BASE_URL}/api/episodes",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "title": "TEST_Production_Status",
                "description": "Test",
                "category": "Paranormal",
                "tone": "Mystérieux",
                "duration": "5-8 min",
                "format": "Court"
            }
        )
        episode_id = create_response.json()["id"]
        
        # Get production status
        response = requests.get(
            f"{BASE_URL}/api/episodes/{episode_id}/production-status",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "progress" in data
        print(f"✓ Production status: {data['status']}, progress: {data['progress']}%")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/episodes/{episode_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )


class TestSettings:
    """Settings endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_get_settings(self, auth_token):
        """GET /api/settings should return settings"""
        response = requests.get(
            f"{BASE_URL}/api/settings",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "test_mode" in data
        print(f"✓ Settings retrieved: test_mode={data['test_mode']}")


class TestStats:
    """Stats endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_get_stats(self, auth_token):
        """GET /api/stats should return episode counts"""
        response = requests.get(
            f"{BASE_URL}/api/stats",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "draft" in data
        assert "completed" in data
        print(f"✓ Stats: total={data['total']}, completed={data['completed']}")


class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_episodes(self):
        """Delete all TEST_ prefixed episodes"""
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["access_token"]
        
        # Get all episodes
        episodes_response = requests.get(
            f"{BASE_URL}/api/episodes",
            headers={"Authorization": f"Bearer {token}"}
        )
        episodes = episodes_response.json()
        
        # Delete TEST_ prefixed episodes
        deleted = 0
        for ep in episodes:
            if ep["title"].startswith("TEST_"):
                requests.delete(
                    f"{BASE_URL}/api/episodes/{ep['id']}",
                    headers={"Authorization": f"Bearer {token}"}
                )
                deleted += 1
        
        print(f"✓ Cleaned up {deleted} test episodes")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
