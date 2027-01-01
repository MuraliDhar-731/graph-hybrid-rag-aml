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


    def test_radius_threshold_and_provenance(self):
        # An alert reference is four edges away, never present at radius three.
        for radius in (3, 4):
            with self.subTest(radius=radius):
                response = self.client.get(
                    "/investigate/A001", params={"q": "alert reference", "max_hops": radius}
                )
                self.assertEqual(response.status_code, 200)
                body = response.json()
                self.assertTrue(all(p["hops"] <= radius for p in body["graph_paths"]))
                refs = [p for p in body["graph_paths"] if p["entity"]["id"] == "REF01"]
                if radius == 3:
                    self.assertEqual(refs, [])
                    self.assertEqual(body["status"], "no_reference_found")
                    self.assertIn("does not establish", body["summary"])
                else:
                    self.assertEqual(body["status"], "analyst_review")
                    self.assertEqual(len(refs), 1)
                    self.assertEqual(refs[0]["hops"], 4)
                    self.assertEqual(
                        [edge["id"] for edge in refs[0]["path"]],
                        ["T001", "T002", "R001", "R002"],
                    )
                    self.assertTrue(all(edge["evidence"] for edge in refs[0]["path"]))
                    self.assertIn("does not establish wrongdoing", body["summary"])

    def test_disconnected_response_preserves_uncertainty(self):
        response = self.client.get("/investigate/A004", params={"q": "review"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "no_reference_found")
        self.assertIn("does not establish that the entity is safe", body["summary"])
        self.assertIn("No legal guidance", body["limitations"])
        self.assertNotIn("REF01", [p["entity"]["id"] for p in body["graph_paths"]])

    def test_unrelated_policy_search_is_empty(self):
        response = self.client.get("/policies/search", params={"q": "quasargalaxy"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_query_limits(self):
        for endpoint in ("/investigate/A001", "/policies/search"):
            for query in ("", "a" * 301):
                with self.subTest(endpoint=endpoint, length=len(query)):
                    self.assertEqual(
                        self.client.get(endpoint, params={"q": query}).status_code, 422
                    )

    def test_policy_search_bounds(self):
        for limit in (0, 6):
            with self.subTest(limit=limit):
                response = self.client.get(
                    "/policies/search", params={"q": "review", "limit": limit}
                )
                self.assertEqual(response.status_code, 422)
        response = self.client.get("/policies/search", params={"q": "review", "limit": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertTrue(response.json()[0]["document_id"])


if __name__ == "__main__":
    unittest.main()

