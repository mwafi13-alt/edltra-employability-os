import unittest
from datetime import date
from pipelines.collection.source_qualification import registry,qualified,dashboard
from pipelines.analysis.strategic_evidence import validate_observation,radar

class MoroccoTests(unittest.TestCase):
    def test_default_deny(self):
        self.assertTrue(registry())
        self.assertTrue(all(not r["collection_allowed"] for r in dashboard()["sources"]))
    def test_missing_permission(self):
        self.assertFalse(qualified("ANAPEC","api",{}))
    def test_scoped_permission(self):
        r={"source_id":"ANAPEC","method":"manual","decision":"approved","reviewer":"synthetic","permission_reference":"synthetic","license":"synthetic","scope":"synthetic","reviewed_on":"2026-01-01","expires_on":"2026-12-31"}
        self.assertTrue(qualified("ANAPEC","manual",r,date(2026,6,1)))
        self.assertFalse(qualified("ANAPEC","api",r,date(2026,6,1)))
        self.assertFalse(qualified("ANAPEC","manual",r,date(2027,1,1)))
    def fixture(self):
        return {"source_id":"LE_MATIN","url":"https://lematin.ma/synthetic-fixture","published_on":"2026-01-01","kind":"employment_announcement","geography":"Demo","sector":"Demo","summary":"Fictional fixture","reference":"Synthetic only"}
    def test_announcement(self):
        self.assertFalse(validate_observation(self.fixture())["confirmed_demand"])
        self.assertIsNone(radar([self.fixture()])["confirmed_opportunities"])
    def test_wrong_host(self):
        r=self.fixture()
        r["url"]="https://example.org/"
        with self.assertRaises(ValueError):
            validate_observation(r)
    def test_empty(self):
        self.assertEqual(radar([])["status"],"awaiting_evidence")
