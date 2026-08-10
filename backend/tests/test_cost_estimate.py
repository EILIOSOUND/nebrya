"""
Test suite for Cost Estimation Feature (Iteration 5)
Tests:
1. Pricing fields in settings (GET/PUT)
2. Cost estimate endpoint for episodes with/without scripts
3. Regression tests for auth, episodes, settings
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "test@nebrya.com"
TEST_PASSWORD = "Test1234!"

# Test script with SCENE markers for proper scene counting
TEST_SCRIPT_WITH_SCENES = """[SCENE 1: Introduction mystérieuse]
Dans les profondeurs de la nuit, une ombre se déplace silencieusement à travers les couloirs abandonnés du vieux manoir. Les murs suintent d'humidité et chaque pas résonne comme un écho du passé.

[SCENE 2: La découverte]
Marie s'arrête devant une porte massive. Ses doigts tremblants effleurent le bois ancien, sentant les gravures sous ses doigts. Elle sait que derrière cette porte se cache un secret que personne n'a osé révéler depuis des décennies.

[SCENE 3: Le secret révélé]
La porte s'ouvre dans un grincement sinistre. À l'intérieur, des centaines de documents jaunis tapissent les murs. Au centre de la pièce, un coffre ancien attend, comme s'il avait toujours su qu'elle viendrait.
"""


class TestAuth:
    """Authentication tests for regression"""
    
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        print(f"PASS: Login successful for {TEST_EMAIL}")
        return data["access_token"]
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        print("PASS: Invalid credentials return 401")


class TestPricingSettings:
    """Test pricing fields in settings"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_settings_returns_pricing_defaults(self):
        """Feature 1: GET /api/settings returns pricing fields with defaults"""
        response = requests.get(f"{BASE_URL}/api/settings", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Check pricing fields exist
        assert "price_gpt_per_1k_tokens" in data, "Missing price_gpt_per_1k_tokens"
        assert "price_elevenlabs_per_1k_chars" in data, "Missing price_elevenlabs_per_1k_chars"
        assert "price_dalle_per_image" in data, "Missing price_dalle_per_image"
        
        # Check default values
        assert data["price_gpt_per_1k_tokens"] == 0.005, f"Expected 0.005, got {data['price_gpt_per_1k_tokens']}"
        assert data["price_elevenlabs_per_1k_chars"] == 0.18, f"Expected 0.18, got {data['price_elevenlabs_per_1k_chars']}"
        assert data["price_dalle_per_image"] == 0.04, f"Expected 0.04, got {data['price_dalle_per_image']}"
        
        print("PASS: GET /api/settings returns pricing fields with correct defaults")
    
    def test_update_pricing_fields(self):
        """Feature 2: PUT /api/settings can update pricing fields"""
        # Update pricing
        new_prices = {
            "price_gpt_per_1k_tokens": 0.01,
            "price_elevenlabs_per_1k_chars": 0.25,
            "price_dalle_per_image": 0.08
        }
        response = requests.put(f"{BASE_URL}/api/settings", json=new_prices, headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify update response
        assert data["price_gpt_per_1k_tokens"] == 0.01
        assert data["price_elevenlabs_per_1k_chars"] == 0.25
        assert data["price_dalle_per_image"] == 0.08
        
        # Verify persistence with GET
        response = requests.get(f"{BASE_URL}/api/settings", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["price_gpt_per_1k_tokens"] == 0.01
        assert data["price_elevenlabs_per_1k_chars"] == 0.25
        assert data["price_dalle_per_image"] == 0.08
        
        print("PASS: PUT /api/settings updates pricing fields and persists correctly")
        
        # Reset to defaults
        requests.put(f"{BASE_URL}/api/settings", json={
            "price_gpt_per_1k_tokens": 0.005,
            "price_elevenlabs_per_1k_chars": 0.18,
            "price_dalle_per_image": 0.04
        }, headers=self.headers)


class TestCostEstimate:
    """Test cost estimate endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token and create test episode"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.test_episode_id = None
    
    def teardown_method(self, method):
        """Cleanup test episode after each test"""
        if self.test_episode_id:
            requests.delete(f"{BASE_URL}/api/episodes/{self.test_episode_id}", headers=self.headers)
    
    def test_cost_estimate_no_script(self):
        """Feature 4: Returns has_estimate: false when episode has no script"""
        # Create episode without script
        response = requests.post(f"{BASE_URL}/api/episodes", json={
            "title": "TEST_CostEstimate_NoScript",
            "description": "Test episode for cost estimate without script",
            "category": "Test",
            "tone": "Neutral",
            "duration": "5-8 min",
            "format": "Short"
        }, headers=self.headers)
        assert response.status_code == 200
        self.test_episode_id = response.json()["id"]
        
        # Get cost estimate
        response = requests.get(f"{BASE_URL}/api/episodes/{self.test_episode_id}/cost-estimate", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["has_estimate"] == False, f"Expected has_estimate=False, got {data}"
        assert "message" in data, "Missing message field"
        
        print("PASS: Cost estimate returns has_estimate=false for episode without script")
    
    def test_cost_estimate_with_script(self):
        """Feature 3: Returns detailed cost breakdown for episode with script"""
        # Create episode
        response = requests.post(f"{BASE_URL}/api/episodes", json={
            "title": "TEST_CostEstimate_WithScript",
            "description": "Test episode for cost estimate with script",
            "category": "Paranormal",
            "tone": "Mystérieux",
            "duration": "12-15 min",
            "format": "Long"
        }, headers=self.headers)
        assert response.status_code == 200
        self.test_episode_id = response.json()["id"]
        
        # Add script via PUT /api/episodes/{id}/script
        response = requests.put(
            f"{BASE_URL}/api/episodes/{self.test_episode_id}/script",
            json={"script": TEST_SCRIPT_WITH_SCENES},
            headers=self.headers
        )
        assert response.status_code == 200, f"Failed to add script: {response.text}"
        
        # Get cost estimate
        response = requests.get(f"{BASE_URL}/api/episodes/{self.test_episode_id}/cost-estimate", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert data["has_estimate"] == True, f"Expected has_estimate=True, got {data}"
        assert "total_cost" in data, "Missing total_cost"
        assert data["currency"] == "EUR", f"Expected currency EUR, got {data.get('currency')}"
        
        # Verify breakdown array (3 items)
        assert "breakdown" in data, "Missing breakdown"
        assert len(data["breakdown"]) == 3, f"Expected 3 breakdown items, got {len(data['breakdown'])}"
        
        # Verify each breakdown item has required fields
        for i, item in enumerate(data["breakdown"]):
            assert "service" in item, f"Breakdown item {i} missing service"
            assert "cost" in item, f"Breakdown item {i} missing cost"
            assert "detail" in item, f"Breakdown item {i} missing detail"
            assert "unit_price" in item, f"Breakdown item {i} missing unit_price"
            assert "already_paid" in item, f"Breakdown item {i} missing already_paid"
        
        # Verify services
        services = [item["service"] for item in data["breakdown"]]
        assert any("GPT" in s for s in services), "Missing GPT service in breakdown"
        assert any("ElevenLabs" in s for s in services), "Missing ElevenLabs service in breakdown"
        assert any("DALL-E" in s for s in services), "Missing DALL-E service in breakdown"
        
        # Verify metrics
        assert "metrics" in data, "Missing metrics"
        metrics = data["metrics"]
        assert "word_count" in metrics, "Missing word_count in metrics"
        assert "char_count" in metrics, "Missing char_count in metrics"
        assert "tts_chars" in metrics, "Missing tts_chars in metrics"
        assert "scene_count" in metrics, "Missing scene_count in metrics"
        assert "estimated_duration_min" in metrics, "Missing estimated_duration_min in metrics"
        
        # Verify scene count (should be 3 based on test script)
        assert metrics["scene_count"] == 3, f"Expected 3 scenes, got {metrics['scene_count']}"
        
        print(f"PASS: Cost estimate returns detailed breakdown - Total: {data['total_cost']} EUR")
        print(f"  - Metrics: {metrics['word_count']} words, {metrics['scene_count']} scenes, ~{metrics['estimated_duration_min']} min")
    
    def test_cost_estimate_nonexistent_episode(self):
        """Test cost estimate returns 404 for non-existent episode"""
        fake_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/episodes/{fake_id}/cost-estimate", headers=self.headers)
        assert response.status_code == 404
        print("PASS: Cost estimate returns 404 for non-existent episode")


class TestRegressionEpisodes:
    """Regression tests for episodes CRUD"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_episodes_list(self):
        """Regression: GET /api/episodes returns list"""
        response = requests.get(f"{BASE_URL}/api/episodes", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: GET /api/episodes returns {len(data)} episodes")
    
    def test_episode_crud(self):
        """Regression: Episode CRUD operations work"""
        # Create
        response = requests.post(f"{BASE_URL}/api/episodes", json={
            "title": "TEST_Regression_CRUD",
            "description": "Test episode for CRUD regression",
            "category": "Test",
            "tone": "Neutral",
            "duration": "5-8 min",
            "format": "Short"
        }, headers=self.headers)
        assert response.status_code == 200
        episode_id = response.json()["id"]
        
        # Read
        response = requests.get(f"{BASE_URL}/api/episodes/{episode_id}", headers=self.headers)
        assert response.status_code == 200
        assert response.json()["title"] == "TEST_Regression_CRUD"
        
        # Update
        response = requests.put(f"{BASE_URL}/api/episodes/{episode_id}", json={
            "title": "TEST_Regression_CRUD_Updated"
        }, headers=self.headers)
        assert response.status_code == 200
        assert response.json()["title"] == "TEST_Regression_CRUD_Updated"
        
        # Delete
        response = requests.delete(f"{BASE_URL}/api/episodes/{episode_id}", headers=self.headers)
        assert response.status_code == 200
        
        # Verify deleted
        response = requests.get(f"{BASE_URL}/api/episodes/{episode_id}", headers=self.headers)
        assert response.status_code == 404
        
        print("PASS: Episode CRUD operations work correctly")


class TestRegressionSettings:
    """Regression tests for settings"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_settings(self):
        """Regression: GET /api/settings returns settings"""
        response = requests.get(f"{BASE_URL}/api/settings", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "test_mode" in data
        assert "webhook_url" in data
        print("PASS: GET /api/settings returns settings")
    
    def test_update_settings(self):
        """Regression: PUT /api/settings updates settings"""
        # Get current
        response = requests.get(f"{BASE_URL}/api/settings", headers=self.headers)
        original = response.json()
        
        # Update
        response = requests.put(f"{BASE_URL}/api/settings", json={
            "test_mode": not original["test_mode"]
        }, headers=self.headers)
        assert response.status_code == 200
        
        # Restore
        response = requests.put(f"{BASE_URL}/api/settings", json={
            "test_mode": original["test_mode"]
        }, headers=self.headers)
        assert response.status_code == 200
        
        print("PASS: PUT /api/settings updates settings")


class TestRegressionVoices:
    """Regression tests for voices endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_voices(self):
        """Regression: GET /api/voices returns voices"""
        response = requests.get(f"{BASE_URL}/api/voices", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "voices" in data
        assert len(data["voices"]) > 0
        print(f"PASS: GET /api/voices returns {len(data['voices'])} voices")


class TestRegressionScriptPreview:
    """Regression tests for script preview/edit"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.test_episode_id = None
    
    def teardown_method(self, method):
        """Cleanup test episode"""
        if self.test_episode_id:
            requests.delete(f"{BASE_URL}/api/episodes/{self.test_episode_id}", headers=self.headers)
    
    def test_script_crud(self):
        """Regression: Script GET/PUT operations work"""
        # Create episode
        response = requests.post(f"{BASE_URL}/api/episodes", json={
            "title": "TEST_Script_Regression",
            "description": "Test episode for script regression",
            "category": "Test",
            "tone": "Neutral",
            "duration": "5-8 min",
            "format": "Short"
        }, headers=self.headers)
        assert response.status_code == 200
        self.test_episode_id = response.json()["id"]
        
        # PUT script
        response = requests.put(
            f"{BASE_URL}/api/episodes/{self.test_episode_id}/script",
            json={"script": "Test script content"},
            headers=self.headers
        )
        assert response.status_code == 200
        
        # GET script
        response = requests.get(f"{BASE_URL}/api/episodes/{self.test_episode_id}/script", headers=self.headers)
        assert response.status_code == 200
        assert response.json()["script"] == "Test script content"
        
        print("PASS: Script GET/PUT operations work correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
