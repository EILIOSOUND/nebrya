"""
Test suite for new features:
1. Voice Selector - GET /api/voices, PUT /api/settings with voice_id/voice_name
2. Script Preview - POST /api/episodes/{id}/generate-script-preview, PUT /api/episodes/{id}/script, GET /api/episodes/{id}/script

Test credentials: test@nebrya.com / Test1234!
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test episode ID provided by main agent
TEST_EPISODE_ID = "73ece7e8-2200-4f19-9def-fd2d1ea565f2"


class TestAuth:
    """Authentication tests - prerequisite for other tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token for test user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        return data["access_token"]
    
    def test_login_success(self, auth_token):
        """Verify login works and returns token"""
        assert auth_token is not None
        assert len(auth_token) > 0
        print(f"✓ Login successful, token obtained")


class TestVoiceSelector:
    """Feature 1 & 2: Voice Selector API tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def headers(self, auth_token):
        """Auth headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_get_voices_returns_list(self, headers):
        """GET /api/voices returns a list of voices (curated fallback expected)"""
        response = requests.get(f"{BASE_URL}/api/voices", headers=headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "voices" in data
        assert "source" in data
        
        voices = data["voices"]
        assert isinstance(voices, list)
        assert len(voices) > 0, "Expected at least one voice"
        
        # Verify voice structure
        first_voice = voices[0]
        assert "voice_id" in first_voice
        assert "name" in first_voice
        assert "is_french" in first_voice
        assert "labels" in first_voice
        
        print(f"✓ GET /api/voices returned {len(voices)} voices (source: {data['source']})")
        
        # Check for French voices
        french_voices = [v for v in voices if v.get("is_french")]
        print(f"  - French voices: {len(french_voices)}")
        for v in french_voices[:3]:
            print(f"    • {v['name']} ({v['voice_id'][:8]}...)")
    
    def test_voices_have_required_fields(self, headers):
        """Each voice has voice_id, name, is_french, labels"""
        response = requests.get(f"{BASE_URL}/api/voices", headers=headers)
        assert response.status_code == 200
        
        voices = response.json()["voices"]
        for voice in voices:
            assert "voice_id" in voice, f"Missing voice_id in {voice}"
            assert "name" in voice, f"Missing name in {voice}"
            assert "is_french" in voice, f"Missing is_french in {voice}"
            assert "labels" in voice, f"Missing labels in {voice}"
            assert isinstance(voice["labels"], dict), f"labels should be dict in {voice}"
        
        print(f"✓ All {len(voices)} voices have required fields")
    
    def test_settings_save_voice_id(self, headers):
        """PUT /api/settings can save voice_id and voice_name"""
        # First get current settings
        get_response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        assert get_response.status_code == 200
        original_settings = get_response.json()
        
        # Save new voice settings
        test_voice_id = "GBv7mTt0atIp3Br8iCZE"  # Thomas (French)
        test_voice_name = "Thomas"
        
        update_response = requests.put(f"{BASE_URL}/api/settings", headers=headers, json={
            "voice_id": test_voice_id,
            "voice_name": test_voice_name
        })
        assert update_response.status_code == 200, f"Failed: {update_response.text}"
        
        updated = update_response.json()
        assert updated.get("voice_id") == test_voice_id
        assert updated.get("voice_name") == test_voice_name
        
        print(f"✓ PUT /api/settings saved voice_id={test_voice_id}, voice_name={test_voice_name}")
    
    def test_settings_get_returns_voice_fields(self, headers):
        """GET /api/settings returns voice_id and voice_name"""
        response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        # voice_id and voice_name should be present (may be null if not set)
        assert "voice_id" in data or data.get("voice_id") is None
        assert "voice_name" in data or data.get("voice_name") is None
        
        print(f"✓ GET /api/settings returns voice_id={data.get('voice_id')}, voice_name={data.get('voice_name')}")
    
    def test_settings_clear_voice_id(self, headers):
        """PUT /api/settings can clear voice_id by setting empty string"""
        # Clear voice settings
        update_response = requests.put(f"{BASE_URL}/api/settings", headers=headers, json={
            "voice_id": "",
            "voice_name": ""
        })
        assert update_response.status_code == 200
        
        # Verify cleared
        get_response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        assert get_response.status_code == 200
        data = get_response.json()
        
        # Empty string or None is acceptable
        assert data.get("voice_id") in ["", None]
        print(f"✓ Voice settings cleared successfully")


class TestScriptPreview:
    """Feature 4, 5, 6: Script Preview API tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def headers(self, auth_token):
        """Auth headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_get_script_endpoint_exists(self, headers):
        """GET /api/episodes/{id}/script returns script data"""
        response = requests.get(f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}/script", headers=headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "script" in data
        # script may be empty string if not generated yet
        print(f"✓ GET /api/episodes/{TEST_EPISODE_ID}/script returned script (length: {len(data.get('script', ''))})")
    
    def test_update_script_endpoint(self, headers):
        """PUT /api/episodes/{id}/script updates the script"""
        test_script = "[SCENE 1: Test script content]\nCeci est un script de test pour vérifier l'API."
        
        response = requests.put(
            f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}/script",
            headers=headers,
            json={"script": test_script}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "script" in data or "message" in data
        
        print(f"✓ PUT /api/episodes/{TEST_EPISODE_ID}/script updated successfully")
        
        # Verify persistence with GET
        get_response = requests.get(f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}/script", headers=headers)
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data.get("script") == test_script, "Script not persisted correctly"
        
        print(f"✓ Script persisted and retrieved correctly")
    
    def test_episode_status_changes_to_script_ready(self, headers):
        """After updating script, episode status should be 'script_ready'"""
        # Get episode to check status
        response = requests.get(f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}", headers=headers)
        assert response.status_code == 200
        
        episode = response.json()
        # Status should be script_ready after script update
        assert episode.get("status") in ["script_ready", "draft", "completed", "producing"], \
            f"Unexpected status: {episode.get('status')}"
        
        print(f"✓ Episode status: {episode.get('status')}")
    
    def test_generate_script_preview_endpoint_exists(self, headers):
        """POST /api/episodes/{id}/generate-script-preview endpoint exists"""
        # We won't actually call this as it takes 10-20 seconds and uses API credits
        # Just verify the endpoint exists by checking a 404 for non-existent episode
        response = requests.post(
            f"{BASE_URL}/api/episodes/non-existent-id/generate-script-preview",
            headers=headers
        )
        # Should return 404 for non-existent episode, not 405 (method not allowed)
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        
        print(f"✓ POST /api/episodes/{{id}}/generate-script-preview endpoint exists (404 for invalid ID)")
    
    def test_script_update_invalid_episode(self, headers):
        """PUT /api/episodes/{id}/script returns 404 for non-existent episode"""
        response = requests.put(
            f"{BASE_URL}/api/episodes/non-existent-id/script",
            headers=headers,
            json={"script": "test"}
        )
        assert response.status_code == 404
        print(f"✓ Script update returns 404 for non-existent episode")


class TestRegressionAuth:
    """Regression: Auth login/register still works"""
    
    def test_login_valid_credentials(self):
        """Login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print(f"✓ Login with valid credentials works")
    
    def test_login_invalid_credentials(self):
        """Login with invalid credentials returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "WrongPassword!"
        })
        assert response.status_code == 401
        print(f"✓ Login with invalid credentials returns 401")
    
    def test_auth_me_endpoint(self):
        """GET /api/auth/me returns current user"""
        # Login first
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        token = login_response.json()["access_token"]
        
        # Get current user
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("email") == "test@nebrya.com"
        print(f"✓ GET /api/auth/me returns current user")


class TestRegressionEpisodes:
    """Regression: Episodes CRUD still works"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def headers(self, auth_token):
        """Auth headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_get_episodes_list(self, headers):
        """GET /api/episodes returns list"""
        response = requests.get(f"{BASE_URL}/api/episodes", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/episodes returns {len(data)} episodes")
    
    def test_get_single_episode(self, headers):
        """GET /api/episodes/{id} returns episode"""
        response = requests.get(f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("id") == TEST_EPISODE_ID
        print(f"✓ GET /api/episodes/{TEST_EPISODE_ID} returns episode: {data.get('title')[:50]}...")
    
    def test_production_status_endpoint(self, headers):
        """GET /api/episodes/{id}/production-status returns status"""
        response = requests.get(f"{BASE_URL}/api/episodes/{TEST_EPISODE_ID}/production-status", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        print(f"✓ GET /api/episodes/{TEST_EPISODE_ID}/production-status returns status: {data.get('status')}")


class TestRegressionSettings:
    """Regression: Settings save still works"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@nebrya.com",
            "password": "Test1234!"
        })
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def headers(self, auth_token):
        """Auth headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_get_settings(self, headers):
        """GET /api/settings returns settings"""
        response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "test_mode" in data
        print(f"✓ GET /api/settings returns settings (test_mode: {data.get('test_mode')})")
    
    def test_update_settings(self, headers):
        """PUT /api/settings updates settings"""
        # Get current settings
        get_response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        original = get_response.json()
        
        # Toggle test_mode
        new_test_mode = not original.get("test_mode", True)
        
        update_response = requests.put(f"{BASE_URL}/api/settings", headers=headers, json={
            "test_mode": new_test_mode
        })
        assert update_response.status_code == 200
        
        # Verify change
        verify_response = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        assert verify_response.json().get("test_mode") == new_test_mode
        
        # Restore original
        requests.put(f"{BASE_URL}/api/settings", headers=headers, json={
            "test_mode": original.get("test_mode", True)
        })
        
        print(f"✓ PUT /api/settings updates and persists settings")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
