import unittest
from pipelines.database.connection import ROOT, connect
from pipelines.collection.manual_import import register_source
from pipelines.collection.research_center import approve_source, bulk_import, review_job

class ResearchCenterTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.sid=register_source(self.db,"fixture","https://example.invalid")
    def test_approval(self):
        with self.assertRaises(ValueError):
            approve_source(self.db,self.sid,"","reason")
        approve_source(self.db,self.sid,"fixture-reviewer","fixture")
        self.assertEqual(self.db.execute("SELECT collection_allowed FROM sources").fetchone(),(1,))
    def test_bulk_and_review(self):
        approve_source(self.db,self.sid,"fixture-reviewer","fixture")
        row=dict(source_id=self.sid,url="https://example.invalid/a",title="fixture",description="fixture")
        results=bulk_import(self.db,[row,row])
        self.assertIn("error",results[1])
        job=results[0]["job_id"]
        review_job(self.db,job,"validated","fixture-reviewer","fixture")
        self.assertEqual(self.db.execute("SELECT validation_status FROM job_ads").fetchone(),("validated",))
        self.assertEqual(self.db.execute("SELECT count(*) FROM validation_log").fetchone(),(1,))
    def test_missing_job(self):
        with self.assertRaises(ValueError):
            review_job(self.db,999,"validated","fixture-reviewer","fixture")
