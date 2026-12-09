import unittest
from pipelines.analysis.graduate_outcomes import report

class OutcomeTests(unittest.TestCase):
    def row(self,month,status,review="validated"):
        return dict(subject="DEMO-1",month=month,status=status,review_status=review,evidence_ref="DEMO-E")
    def run_report(self,rows):
        return report("TS_GTL","DEMO-C",["DEMO-1","DEMO-2"],rows)
    def test_transition(self):
        r=self.run_report([self.row(3,"seeking_employment"),self.row(6,"employed")])
        self.assertIn({"from":"seeking_employment","to":"employed","count":1},r["transitions"][0]["counts"])
    def test_pending(self):
        r=self.run_report([self.row(3,"employed","pending")])
        self.assertEqual(r["followup"][0]["subjects"],["DEMO-1","DEMO-2"])
    def test_no_carry_forward(self):
        r=self.run_report([self.row(3,"employed")])
        self.assertEqual(r["checkpoints"][1]["counts"]["unknown"],2)
    def test_denominator(self):
        r=self.run_report([self.row(6,"employed")])
        self.assertEqual(r["checkpoints"][1]["documented_employment"]["value"],0.5)
        self.assertIsNone(r["causal_impact"])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_report([self.row(3,"employed"),self.row(3,"not_seeking")])
