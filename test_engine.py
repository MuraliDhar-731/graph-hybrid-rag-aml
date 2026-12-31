import json
import subprocess
import sys
import unittest
from engine import InvestigationEngine, vector


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = InvestigationEngine()

    def test_multihop_reference_path(self):
        result = self.engine.investigate("A001", "alert reference")
        self.assertEqual(result["status"], "analyst_review")
        reference = next(p for p in result["graph_paths"] if p["entity"]["id"] == "REF01")
        self.assertEqual(reference["hops"], 4)
        self.assertEqual([e["id"] for e in reference["path"]], ["T001", "T002", "R001", "R002"])

    def test_radius(self):
        result = self.engine.investigate("A001", "evidence", max_hops=3)
        self.assertEqual(result["status"], "no_reference_found")

    def test_disconnected(self):
        self.assertEqual(self.engine.investigate("A004", "review")["status"], "no_reference_found")

    def test_no_unsubstantiated_exoneration(self):
        self.assertIn("does not establish", self.engine.investigate("A004", "review")["summary"])

    def test_unknown(self):
        with self.assertRaises(KeyError):
            self.engine.investigate("not-present", "review")

    def test_policy_rank(self):
        hits = self.engine.policies.search("data minimization")
        self.assertEqual(hits[0].document_id, "P03")
        self.assertTrue(hits[0].text)

    def test_unrelated(self):
        self.assertEqual(self.engine.policies.search("quasargalaxy"), [])

    def test_vector(self):
        self.assertEqual(vector("evidence"), vector("evidence"))
        self.assertAlmostEqual(sum(x*x for x in vector("evidence")), 1)

    def test_cli(self):
        run = subprocess.run([sys.executable, "demo.py", "--entity", "A001"], capture_output=True,
                             text=True, check=True)
        self.assertEqual(json.loads(run.stdout)["status"], "analyst_review")


if __name__ == "__main__":
    unittest.main()
