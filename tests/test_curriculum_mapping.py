import sqlite3
import unittest
from pipelines.database.connection import ROOT
from pipelines.analysis.curriculum_mapping import propose,review,summary

class MappingTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.addCleanup(self.db.close)
        self.row={"year":1,"unit_code":"FIX","sequence_code":"S1","skill_code":"FIX-1","evidence_text":"Fixture"}
    def seed(self):
        with self.db:
            self.db.execute("INSERT INTO curriculum_units(id,programme_code,academic_year,unit_code,title,official_source) VALUES (1,'TS_GTL',1,'FIX','Fixture','fictional')")
            self.db.execute("INSERT INTO curriculum_sequences(id,unit_id,sequence_code,title,official_hours) VALUES (1,1,'S1','Fixture sequence',10)")
            self.db.execute("INSERT INTO skills(id,code,label,category) VALUES (1,'FIX-1','Fixture','technical')")
    def test_empty(self):
        self.assertEqual(summary(self.db)["status"],"awaiting_curriculum")
    def test_unknown(self):
        with self.assertRaises(ValueError):
            propose(self.db,[self.row])
    def test_repeat(self):
        self.seed()
        self.assertEqual(propose(self.db,[self.row])["inserted"],1)
        self.assertEqual(propose(self.db,[self.row])["existing"],1)
        self.assertEqual(summary(self.db)["mapping_statuses"],{"pending":1})
    def test_rollback(self):
        self.seed()
        with self.assertRaises(ValueError):
            propose(self.db,[self.row,dict(self.row,evidence_text="not present")])
        self.assertEqual(summary(self.db)["mapping_statuses"],{})
    def test_review(self):
        self.seed()
        propose(self.db,[self.row])
        review(self.db,1,1,"validated","fixture reviewer","fixture reason")
        self.assertEqual(summary(self.db)["mapping_statuses"],{"validated":1})
        self.assertEqual(self.db.execute("SELECT count(*) FROM validation_log").fetchone()[0],1)
