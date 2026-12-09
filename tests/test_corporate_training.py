import sqlite3
import unittest
from pipelines.analysis import corporate_training as t, hr_validation as h
from pipelines.collection import company_intelligence as c

class CorporateTrainingTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.hr=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.addCleanup(self.hr.close)
        c.initialize(self.db)
        h.initialize(self.hr)
        self.cid=c.register(self.db,"DEMO-C","Demo","Demo")
        c.review_company(self.db,self.cid,"validated","DEMO-R","Demo")
    def add(self,statement="Synthetic need",kind="continuing_education",approved=True):
        fid=h.submit(self.hr,dict(company_ref="DEMO-C",programme="TS_GTL",kind=kind,subject_ref="DEMO-EXCEL",statement=statement,evidence_ref="DEMO-E",permission_ref="DEMO-P"))
        if approved:
            h.review(self.hr,fid,"validated","DEMO-R","Demo")
    def report(self):
        return t.report(self.db,self.hr,"TS_GTL")
    def test_distinct_company(self):
        self.add()
        self.add("Second observation")
        r=self.report()
        self.assertEqual(r["needs"][0]["distinct_companies"],1)
        self.assertEqual(len(r["needs"][0]["feedback"]),2)
        self.assertIsNone(r["paid_enrolments"])
    def test_pending(self):
        self.add(approved=False)
        self.assertEqual(self.report()["needs"],[])
        self.assertEqual(self.report()["excluded"],1)
    def test_kind(self):
        self.add(kind="internship")
        self.assertEqual(self.report()["needs"],[])
    def test_revoked(self):
        self.add()
        c.review_company(self.db,self.cid,"rejected","DEMO-R","Demo")
        self.assertEqual(self.report()["needs"],[])
    def test_empty(self):
        self.assertIsNone(self.report()["revenue_forecast"])
        self.assertFalse(self.report()["operational_authorized"])
