import sqlite3
import unittest
from pipelines.analysis import employer_advisory as a, hr_validation as hr
from pipelines.collection import company_intelligence as c

class AdvisoryTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.hr=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.addCleanup(self.hr.close)
        a.initialize(self.db)
        hr.initialize(self.hr)
        self.cid=c.register(self.db,"DEMO-COMPANY","Demo","Demo")
        c.review_company(self.db,self.cid,"validated","DEMO-R","Demo")
        self.fid=hr.submit(self.hr,dict(company_ref="DEMO-COMPANY",programme="TS_GTL",kind="competency",subject_ref="DIG-001",statement="Demo Excel",evidence_ref="DEMO-E",permission_ref="DEMO-P"))
        a.meeting(self.db,"DEMO-M","TS_GTL","Demo agenda","DEMO-MINUTES")
        self.rec=dict(company_id=self.cid,feedback_id=self.fid,programme="TS_GTL",meeting_ref="DEMO-M",proposal="Demo practice")
    def step(self,stage,data,actor="DEMO-A"):
        a.append(self.db,self.hr,"DEMO-CYCLE",stage,actor,data)
    def recommend(self):
        hr.review(self.hr,self.fid,"validated","DEMO-R","Demo")
        self.step("recommendation",self.rec)
    def test_pending(self):
        with self.assertRaises(ValueError):
            self.step("recommendation",self.rec)
    def test_skip(self):
        with self.assertRaises(ValueError):
            self.step("decision",dict(decision="approved",reason="Demo"))
    def test_separation(self):
        self.recommend()
        with self.assertRaises(ValueError):
            self.step("decision",dict(decision="approved",reason="Demo"))
    def test_rejection(self):
        self.recommend()
        self.step("decision",dict(decision="rejected",reason="Demo"),"DEMO-D")
        with self.assertRaises(PermissionError):
            self.step("action",dict(owner="DEMO-O",description="Demo",metric="count",target=2))
    def test_full(self):
        self.recommend()
        self.step("decision",dict(decision="approved",reason="Demo"),"DEMO-D")
        self.step("action",dict(owner="DEMO-O",description="Demo",metric="count",target=2))
        self.step("outcome",dict(actual=1,evidence_ref="DEMO-E2",limitations="Demo"))
        self.step("lesson",dict(interpretation="Target missed",next_step="Review"))
        result=a.report(self.db,"DEMO-CYCLE")
        self.assertFalse(result["target_achieved"])
        self.assertIsNone(result["causal_effect"])
        self.assertEqual(len(result["stages"]),5)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM advisory_event")
    def test_mismatch(self):
        hr.review(self.hr,self.fid,"validated","DEMO-R","Demo")
        other=c.register(self.db,"DEMO-OTHER","Demo","Demo")
        c.review_company(self.db,other,"validated","DEMO-R","Demo")
        with self.assertRaises(ValueError):
            self.step("recommendation",dict(self.rec,company_id=other))

    def test_missing_meeting(self):
        hr.review(self.hr,self.fid,"validated","DEMO-R","Demo")
        with self.assertRaises(ValueError):
            self.step("recommendation",dict(self.rec,meeting_ref="DEMO-MISSING"))
    def test_revoked_company(self):
        self.recommend()
        c.review_company(self.db,self.cid,"rejected","DEMO-R","Demo")
        with self.assertRaises(PermissionError):
            self.step("decision",dict(decision="approved",reason="Demo"),"DEMO-D")
