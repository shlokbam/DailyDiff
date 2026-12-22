import unittest
import os
import json
import sqlite3
from fastapi.testclient import TestClient
from app.main import app
from app.config import DB_PATH, HISTORY_FILE_PATH

class TestDailyDiffAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        
    def setUp(self):
        # Setup clean test environment or check database status
        # We can perform simple tests against the active endpoints
        pass

    def test_status_endpoint(self):
        """Test GET /api/status returns online status."""
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "online")

    def test_invalid_email_subscription(self):
        """Test POST /api/subscribe with an invalid email formatting."""
        response = self.client.post("/api/subscribe", json={"email": "not-an-email"})
        self.assertEqual(response.status_code, 422) # Unprocessable Entity (Validation Error)

if __name__ == "__main__":
    unittest.main()
