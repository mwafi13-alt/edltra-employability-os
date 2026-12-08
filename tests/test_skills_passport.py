import sqlite3,unittest
from pathlib import Path
from pipelines.analysis.skills_passport import profile,portfolio_export,learning_summary
class PassportTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
    def tearDown(self):
        self.db.close()
    def row(self,level,status="validated"):
        return {"skill":"DIG-001","level":level,"source":"mission","artifact_ref":f"DEMO-A{level}","status":status,"review_ref":None if status=="pending" else "DEMO-R1"}
    def make(self,rows):
        return profile(self.db,"TS_GTL","DEMO-1",rows)
    def test_empty(self):
        self.assertEqual(self.make([])["skills"][0]["simulated_level"],0)
    def test_progression(self):
        self.assertEqual(self.make([self.row(1),self.row(2)])["skills"][0]["simulated_level"],2)
    def test_gap(self):
        self.assertEqual(self.make([self.row(3)])["skills"][0]["simulated_level"],0)
    def test_pending(self):
        self.assertEqual(self.make([self.row(1,"pending")])["skills"][0]["simulated_level"],0)
    def test_rejected(self):
        self.assertEqual(self.make([self.row(1,"rejected")])["skills"][0]["simulated_level"],0)
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.make([self.row(1),self.row(1)])
    def test_real_subject_denied(self):
        with self.assertRaises(ValueError): profile(self.db,"TS_GTL","student",[])
    def test_review_reference(self):
        r=self.row(1)
        r["review_ref"]=None
        with self.assertRaises(ValueError): self.make([r])
    def test_export(self):
        self.assertFalse(portfolio_export(self.make([]))["credential_issued"])
    def test_learning(self):
        p=self.make([self.row(1)])
        self.assertEqual(learning_summary([p])["distribution"][0]["counts_by_level"],[0,1,0,0,0])
        with self.assertRaises(ValueError): learning_summary([p,p])
