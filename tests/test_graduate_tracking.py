import unittest
from pipelines.analysis.graduate_tracking import report
class GraduateTests(unittest.TestCase):
    def row(self,i,status,month=6,review="validated"):
        return {"subject":f"DEMO-{i}","month":month,"status":status,"review_status":review,"evidence_ref":"DEMO-E1"}
    def run_report(self,rows,members=None,month=6):
        return report("TS_GTL","DEMO-COHORT",["DEMO-1","DEMO-2"] if members is None else members,rows,month)
    def test_empty(self):
        self.assertIsNone(self.run_report([],[])["knowledge_rate"]["value"])
    def test_unknown(self):
        r=self.run_report([])
        self.assertEqual(r["counts"]["unknown"],2)
        self.assertIsNone(r["employment_among_known"]["value"])
    def test_employment(self):
        r=self.run_report([self.row(1,"employed")])
        self.assertEqual(r["documented_employment"]["value"],0.5)
        self.assertEqual(r["employment_upper_bound"]["value"],1)
        self.assertFalse(r["knowledge_target_met"])
    def test_education(self):
        r=self.run_report([self.row(1,"further_education"),self.row(2,"not_seeking")])
        self.assertEqual(r["adapted_career_outcomes"]["value"],1)
        self.assertEqual(r["documented_employment"]["value"],0)
    def test_pending(self):
        self.assertEqual(self.run_report([self.row(1,"employed",review="pending")])["counts"]["unknown"],2)
    def test_checkpoint(self):
        self.assertEqual(self.run_report([self.row(1,"employed",3)])["counts"]["unknown"],2)
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_report([self.row(1,"employed"),self.row(1,"not_seeking")])
    def test_member(self):
        with self.assertRaises(ValueError): self.run_report([self.row(3,"employed")])
    def test_duplicate_member(self):
        with self.assertRaises(ValueError): self.run_report([],["DEMO-1","DEMO-1"])
    def test_real_denied(self):
        with self.assertRaises(ValueError): self.run_report([],["student"])
