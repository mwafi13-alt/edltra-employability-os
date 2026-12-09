import sqlite3
import unittest
from pipelines.analysis import opportunity_management as o, hr_validation as h
from pipelines.collection import company_intelligence as c

class OpportunityTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.hr=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.addCleanup(self.hr.close)
        c.initialize(self.db)
        h.initialize(self.hr)
        o.initialize(self.db)
        self.cid=c.register(self.db,"DEMO-C","Demo","Demo")
        c.review_company(self.db,self.cid,"validated","DEMO-R","Demo")
        self.fid=h.submit(self.hr,dict(company_ref="DEMO-C",programme="TS_GTL",kind="internship",subject_ref="DEMO-O",statement="Synthetic offer",evidence_ref="DEMO-E",permission_ref="DEMO-P"))
    def register(self,kind="internship"):
        o.register(self.db,self.hr,"DEMO-O",self.cid,self.fid,"TS_GTL",kind,1)
    def approve(self):
        h.review(self.hr,self.fid,"validated","DEMO-R","Demo")
    def test_pending(self):
        with self.assertRaises(PermissionError):
            self.register()
    def test_scope(self):
        self.approve()
        with self.assertRaises(ValueError):
            self.register("employment")
    def test_capacity(self):
        self.approve()
        self.register()
        o.reserve(self.db,self.hr,"DEMO-O","DEMO-S","DEMO-R")
        with self.assertRaises(ValueError):
            o.reserve(self.db,self.hr,"DEMO-O","DEMO-S2","DEMO-R")
        self.assertEqual(o.report(self.db,self.hr,"TS_GTL")["offers"][0]["available"],0)
    def test_revoked(self):
        self.approve()
        self.register()
        c.review_company(self.db,self.cid,"rejected","DEMO-R","Demo")
        with self.assertRaises(PermissionError):
            o.reserve(self.db,self.hr,"DEMO-O","DEMO-S","DEMO-R")
        self.assertFalse(o.report(self.db,self.hr,"TS_GTL")["offers"][0]["eligible"])
    def test_self_review(self):
        self.approve()
        self.register()
        with self.assertRaises(ValueError):
            o.reserve(self.db,self.hr,"DEMO-O","DEMO-S","DEMO-S")
