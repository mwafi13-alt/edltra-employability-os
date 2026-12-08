import sqlite3,unittest
from pathlib import Path
from pipelines.analysis.career_matching import compare,development_plan
class CareerTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
        self.r={"skill":"DIG-001","target_level":2,"priority":"required","evidence_ref":"DEMO-JOB"}
        self.o={"skill":"DIG-001","level":1,"source":"mission","artifact_ref":"DEMO-A1","status":"validated","review_ref":"DEMO-R1"}
    def tearDown(self):
        self.db.close()
    def run_match(self,obs,req=None):
        return compare(self.db,"TS_GTL","DEMO-1",obs,[self.r] if req is None else req)
    def test_empty(self):
        self.assertEqual(self.run_match([],[])["status"],"insufficient_evidence")
    def test_not_assessed(self):
        self.assertEqual(self.run_match([])["requirements"][0]["status"],"not_assessed")
    def test_development(self):
        self.assertEqual(self.run_match([self.o])["requirements"][0]["status"],"development_needed")
    def test_match(self):
        self.r["target_level"]=1
        self.assertEqual(self.run_match([self.o])["requirements"][0]["status"],"documented_match")
    def test_unknown(self):
        self.r["target_level"]=None
        self.assertEqual(self.run_match([self.o])["requirements"][0]["status"],"requirement_unknown")
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_match([], [self.r,self.r])
    def test_reference(self):
        self.r["evidence_ref"]="real"
        with self.assertRaises(ValueError): self.run_match([])
    def test_plan(self):
        r=self.run_match([self.o])
        self.assertFalse(r["automatic_rejection"])
        self.assertIsNone(r["employment_prediction"])
        self.assertEqual(development_plan(r)["actions"][0]["action"],"propose_practice")
