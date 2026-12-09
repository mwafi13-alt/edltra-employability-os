import sqlite3,unittest
from pipelines.database.connection import ROOT
from pipelines.collection import company_intelligence as companies
from pipelines.analysis import management_intelligence as m, career_center as c, hr_validation as h, opportunity_management as o, cbe, mission_workflow as w

class ManagementTests(unittest.TestCase):
    def setUp(self):
        self.db,self.hr,self.skills=[sqlite3.connect(":memory:") for _ in range(3)]
        for db in (self.db,self.hr,self.skills): self.addCleanup(db.close)
        companies.initialize(self.db)
        c.initialize(self.db)
        o.initialize(self.db)
        h.initialize(self.hr)
        self.skills.executescript((ROOT/"config/schema.sql").read_text())
        cbe.initialize(self.skills)
        w.initialize(self.skills)
    def report(self,students=None,runs=None):
        return m.report(self.db,self.hr,self.skills,"TS_GTL",students or [],"DEMO-C",["DEMO-1"],[],runs or [])
    def test_empty(self):
        r=self.report()
        self.assertIsNone(r["confirmed_placements"])
        self.assertIsNone(r["market_intelligence"])
        self.assertEqual(r["graduate_checkpoints"][0]["counts"]["unknown"],1)
        self.assertFalse(r["publication_authorized"])
    def test_internship(self):
        c.plan(self.db,"DEMO-I","DEMO-1","DEMO-C","TS_GTL",1,"2026-06-01","2026-07-01")
        self.assertEqual(self.report()["internships"],[dict(year=1,stage="planned",count=1)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.report(["DEMO-1","DEMO-1"])
    def test_unknown_run(self):
        with self.assertRaises(ValueError): self.report(runs=["DEMO-R"])
    def test_real_student(self):
        with self.assertRaises(PermissionError): self.report(["real"])
