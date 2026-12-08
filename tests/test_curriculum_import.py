import sqlite3
import unittest
from pipelines.database.connection import ROOT
from pipelines.collection.curriculum_import import check,import_curriculum

def fixture():
    return {"programme":"TS_GTL","official_source":"fictional test fixture","expected_hours":{"1":10,"2":20},"units":[{"year":y,"code":"TEST","title":"Fixture","sequences":[{"code":"S1","title":"Fixture sequence","hours":y*10}]} for y in (1,2)]}

class CurriculumTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.addCleanup(self.db.close)
    def test_hours(self):
        self.assertEqual(check(fixture())[1],{1:10,2:20})
    def test_mismatch(self):
        d=fixture()
        d["expected_hours"]["1"]=11
        with self.assertRaises(ValueError):
            check(d)
    def test_permission(self):
        with self.assertRaises(PermissionError):
            import_curriculum(self.db,fixture())
    def test_idempotent(self):
        self.assertEqual(import_curriculum(self.db,fixture(),True)["inserted_sequences"],2)
        self.assertEqual(import_curriculum(self.db,fixture(),True)["inserted_sequences"],0)
    def test_conflict(self):
        import_curriculum(self.db,fixture(),True)
        d=fixture()
        d["units"][1]["sequences"][0]["title"]="Changed"
        with self.assertRaises(ValueError):
            import_curriculum(self.db,d,True)
        self.assertEqual(self.db.execute("SELECT count(*) FROM curriculum_sequences").fetchone()[0],2)
