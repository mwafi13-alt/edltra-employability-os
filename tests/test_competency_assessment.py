import unittest
from pipelines.analysis.competency_assessment import assess

class AssessmentTests(unittest.TestCase):
    def test_no_evidence(self):
        self.assertEqual(assess("TEC-001",{})["level"],0)
    def test_consecutive(self):
        evidence={i:{"approved":True,"reference":f"fixture-{i}"} for i in range(1,4)}
        self.assertEqual(assess("TEC-001",evidence)["level"],3)
    def test_gap(self):
        self.assertEqual(assess("TEC-001",{3:{"approved":True,"reference":"fixture"}})["level"],0)
    def test_rejected(self):
        self.assertEqual(assess("TEC-001",{1:{"approved":False,"reference":"fixture"}})["level"],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            assess("TEC-001",{1:{"approved":"yes","reference":"fixture"}})
        with self.assertRaises(ValueError):
            assess("UNKNOWN",{})
