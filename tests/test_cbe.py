import sqlite3
import unittest
from pipelines.database.connection import ROOT
from pipelines.analysis import cbe

class CBETests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        with self.db:
            self.db.execute("INSERT INTO curriculum_units VALUES (1,'TS_GTL',1,'FIX','Fixture','fictional')")
            self.db.execute("INSERT INTO curriculum_sequences VALUES (1,1,'S1','Fixture sequence',10)")
            self.db.execute("INSERT INTO skills(id,code,label,category) VALUES (1,'DIG-001','Excel','digital')")
            self.db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) VALUES (1,1,'Fixture','validated')")
        cbe.initialize(self.db)
    def rubric(self,level=1,reviewer="DEMO-R"):
        cbe.rubric(self.db,f"DEMO-RUB{level}","TS_GTL",1,"DIG-001",level,"Calculate","Correct calculation","DEMO-A",reviewer)
    def attempt(self,level=1):
        self.rubric(level)
        cbe.submit(self.db,f"DEMO-T{level}",f"DEMO-RUB{level}","DEMO-1","mission",f"DEMO-F{level}","DEMO-S")
    def level(self):
        return cbe.profile(self.db,"TS_GTL","DEMO-1")["skills"][0]["simulated_level"]
    def test_end_to_end(self):
        for level in (1,2):
            self.attempt(level)
            cbe.review(self.db,f"DEMO-T{level}","DEMO-R","validated","Correct")
        self.assertEqual(self.level(),2)
        self.assertEqual(cbe.analytics(self.db,"TS_GTL",["DEMO-1"])["distribution"][0]["counts_by_level"],[0,0,1,0,0])
    def test_pending(self):
        self.attempt()
        self.assertEqual(self.level(),0)
    def test_rejected(self):
        self.attempt()
        cbe.review(self.db,"DEMO-T1","DEMO-R","rejected","Incorrect")
        self.assertEqual(self.level(),0)
    def test_gap(self):
        self.attempt(2)
        cbe.review(self.db,"DEMO-T2","DEMO-R","validated","Correct")
        self.assertEqual(self.level(),0)
    def test_alignment(self):
        with self.db: self.db.execute("UPDATE curriculum_skills SET validation_status='pending'")
        with self.assertRaises(ValueError): self.rubric()
    def test_self_review(self):
        self.attempt()
        with self.assertRaises(PermissionError): cbe.review(self.db,"DEMO-T1","DEMO-S","validated","Correct")
    def test_rubric_self_review(self):
        with self.assertRaises(ValueError): self.rubric(reviewer="DEMO-A")
    def test_immutable(self):
        self.attempt()
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("DELETE FROM cbe_attempt")
