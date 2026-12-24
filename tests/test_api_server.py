import unittest

from fastapi.testclient import TestClient

from api_server import app


class TestApiServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_ask_validation_error_for_empty_question(self):
        response = self.client.post("/api/ask", json={"question": "", "top_k": 4})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
