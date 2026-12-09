import sqlite3
import unittest
from pipelines.analysis import career_center as c

class CareerCenterTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        c.initialize(self.db)
    def plan(self,identifier="DEMO-I",year=1,student="DEMO-S"):
        c.plan(self.db,identifier,student,"DEMO-C","TS_GTL",year,"2027-02-01","2027-03-01")
    def test_two_years(self):
        self.plan()
        self.plan("DEMO-I2",2)
        self.assertEqual(len(c.report(self.db,"TS_GTL")["counts"]),2)
    def test_duplicate(self):
        self.plan()
        with self.assertRaises(sqlite3.IntegrityError):
            self.plan("DEMO-I2")
    def test_real_denied(self):
        with self.assertRaises(PermissionError):
            self.plan(student="real")
    def test_skip(self):
        self.plan()
        with self.assertRaises(ValueError):
            c.advance(self.db,"DEMO-I","completed","DEMO-A","DEMO-E")
    def test_full(self):
        self.plan()
        for stage in c.STAGES:
            c.advance(self.db,"DEMO-I",stage,"DEMO-R" if stage=="evaluated" else "DEMO-A","DEMO-E")
        r=c.report(self.db,"TS_GTL")
        self.assertEqual(r["counts"],[dict(year=1,stage="evaluated",count=1)])
        self.assertIsNone(r["confirmed_placements"])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM internship_event")
