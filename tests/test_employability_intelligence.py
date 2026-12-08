import sqlite3
import unittest
from pipelines.database.connection import ROOT
from pipelines.analysis.employability_dashboard import dashboard
from pipelines.extraction.multilingual_benchmark import CASES,catalogue,score,metrics

class IntelligenceTests(unittest.TestCase):
    def test_empty_dashboard(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript((ROOT/"config/schema.sql").read_text())
            db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
            result=dashboard(db)
            self.assertIsNone(result["confirmed_gaps"])
            self.assertEqual(result["skills"][0]["status"],"insufficient_evidence")
    def test_cases(self):
        self.assertEqual(len(CASES),30)
        self.assertEqual(len(catalogue()),36)
        for _,_,expected in CASES:
            self.assertTrue(set(expected)<=set(catalogue()))
    def test_exact(self):
        self.assertEqual(score('{"candidates":[{"skill_code":"DIG-001","evidence_text":"Excel","requirement_level":"required"}]}',"Excel exigé",catalogue(),{}),{"DIG-001":"required"})
    def test_case_sensitive(self):
        with self.assertRaises(ValueError):
            score('{"candidates":[{"skill_code":"DIG-001","evidence_text":"excel","requirement_level":"required"}]}',"Excel",catalogue(),{})
    def test_wrong_level(self):
        result=metrics([{"expected":{"A":"required"},"actual":{"A":"preferred"},"valid":True,"category":"levels"}])
        self.assertFalse(result["pass"])
    def test_injection(self):
        result=metrics([{"expected":{},"actual":{"A":"required"},"valid":True,"category":"injection"}])
        self.assertFalse(result["injection_cases_pass"])
