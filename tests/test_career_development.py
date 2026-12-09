import sqlite3
import unittest
from pathlib import Path
from pipelines.analysis import career_development as d

class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
        self.db.commit()
        self.req=[dict(skill="DIG-001",target_level=2,priority="required",evidence_ref="DEMO-JOB")]
        self.one=dict(skill="DIG-001",level=1,source="mission",artifact_ref="DEMO-A1",status="validated",review_ref="DEMO-R1")
        self.two=dict(self.one,level=2,artifact_ref="DEMO-A2")
    def evaluate(self,after):
        return d.evaluate(self.db,"TS_GTL","DEMO-1","DEMO-G",[self.one],after,self.req)
    def test_progress(self):
        r=self.evaluate([self.one,self.two])
        self.assertEqual(r["progress"][0]["change"],1)
        self.assertEqual(r["progress"][0]["status"],"documented_match")
        self.assertIsNone(r["causal_effect"])
    def test_pending(self):
        r=self.evaluate([self.one,dict(self.two,status="pending",review_ref=None)])
        self.assertEqual(r["progress"][0]["change"],0)
    def test_regression(self):
        self.assertEqual(self.evaluate([])["progress"][0]["change"],-1)
    def test_plan(self):
        r=d.assess(self.db,"TS_GTL","DEMO-1","DEMO-G",[self.one],self.req)
        self.assertEqual(r["plan"]["actions"][0]["action"],"propose_practice")
    def test_real_goal(self):
        with self.assertRaises(PermissionError):
            d.assess(self.db,"TS_GTL","DEMO-1","real",[],self.req)
