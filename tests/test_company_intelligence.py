import sqlite3
import unittest
from datetime import date
from pipelines.collection.company_intelligence import initialize,register,record_signal,review_company,propose,dashboard

class CompanyTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        initialize(self.db)
        self.c=register(self.db,"Synthetic Company","Demo City","Demo Sector")
        self.obs={"source_id":"LE_MATIN","url":"https://lematin.ma/synthetic","published_on":"2026-01-01","kind":"investment_announcement","geography":"Demo","sector":"Demo","summary":"Synthetic only","reference":"Synthetic only"}
        today=date.today().isoformat()
        self.permission={"source_id":"LE_MATIN","method":"manual","decision":"approved","reviewer":"synthetic","permission_reference":"synthetic","license":"synthetic","scope":"synthetic","reviewed_on":today,"expires_on":today}
    def test_dedup(self):
        self.assertEqual(register(self.db," synthetic  company ","DEMO CITY","Demo Sector"),self.c)
    def test_conflict(self):
        with self.assertRaises(ValueError):
            register(self.db,"Synthetic Company","Demo City","Other")
    def test_denied(self):
        with self.assertRaises(PermissionError):
            record_signal(self.db,self.c,self.obs,{})
    def test_signal_repeat(self):
        a=record_signal(self.db,self.c,self.obs,self.permission)
        self.assertEqual(a,record_signal(self.db,self.c,self.obs,self.permission))
    def test_review(self):
        review_company(self.db,self.c,"validated","synthetic","synthetic")
        self.assertEqual(dashboard(self.db)["companies"],{"validated":1})
        self.assertEqual(self.db.execute("SELECT count(*) FROM review").fetchone()[0],1)
    def test_proposal(self):
        s=record_signal(self.db,self.c,self.obs,self.permission)
        a=propose(self.db,self.c,s,"TS_GTL","internship","synthetic")
        self.assertEqual(a,propose(self.db,self.c,s,"TS_GTL","internship","synthetic"))
        self.assertIsNone(dashboard(self.db)["confirmed_partnerships"])
    def test_cross_company(self):
        s=record_signal(self.db,self.c,self.obs,self.permission)
        other=register(self.db,"Other","Demo City","Demo Sector")
        with self.assertRaises(ValueError):
            propose(self.db,other,s,"TS_GTL","employment","synthetic")
    def test_rejected(self):
        s=record_signal(self.db,self.c,self.obs,self.permission)
        propose(self.db,self.c,s,"TS_GTL","employment","synthetic")
        review_company(self.db,self.c,"rejected","synthetic","synthetic")
        self.assertEqual(dashboard(self.db)["unconfirmed_opportunities"],{})
