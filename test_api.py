import unittest
from fastapi.testclient import TestClient
from api import app


class APITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json()["dataset"], "synthetic")

    def test_populated(self):
        response = self.client.get("/investigate/A001", params={"q": "evidence"})
        self.assertEqual(response.status_code, 200)
        response = response.json()
        self.assertEqual(response["status"], "analyst_review")
        self.assertTrue(response["policy_evidence"])

    def test_404(self):
        self.assertEqual(self.client.get("/investigate/UNKNOWN").status_code, 404)

    def test_bounds(self):
        self.assertEqual(self.client.get("/investigate/A001?max_hops=9").status_code, 422)

    def test_search(self):
        response = self.client.get("/policies/search", params={"q": "data minimization"})
        self.assertEqual(response.json()[0]["document_id"], "P03")


if __name__ == "__main__":
    unittest.main()
