import sqlite3
import unittest
from pathlib import Path
from pipelines.analysis.curriculum_gap import compare

class GapTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
    def tearDown(self):
        self.db.close()
    def curriculum(self,programme="TS_GTL",status=None):
        u=self.db.execute("INSERT INTO curriculum_units(programme_code,academic_year,unit_code,title,official_source) VALUES (?,1,'U1','Demo','synthetic')",(programme,)).lastrowid
        q=self.db.execute("INSERT INTO curriculum_sequences(unit_id,sequence_code,title,official_hours) VALUES (?,'S1','Excel',10)",(u,)).lastrowid
        if status:
            self.db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) VALUES (?,1,'Excel',?)",(q,status))
    def market(self):
        self.db.execute("INSERT INTO sources(name,base_url,terms_reviewed_at,collection_allowed) VALUES ('Demo','https://example.org','2026-01-01',1)")
        self.db.execute("INSERT INTO job_ads(source_id,original_url,title,collected_at,description_original,content_sha256,validation_status,beginner_accepted) VALUES (1,'https://example.org/demo','Demo','2026-01-01','Excel',?,'validated',1)",("a"*64,))
        self.db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,requirement_level,extraction_method,validation_status) VALUES (1,1,'Excel','required','manual','validated')")
    def status(self):
        r=compare(self.db)
        self.assertIsNone(r["confirmed_gaps"])
        self.assertFalse(r["curriculum_changes_authorized"])
        return r["skills"][0]["status"]
    def test_empty(self):
        self.assertEqual(self.status(),"insufficient_evidence")
    def test_market_only(self):
        self.market()
        self.assertEqual(self.status(),"insufficient_evidence")
    def test_overlap(self):
        self.market()
        self.curriculum(status="validated")
        self.assertEqual(self.status(),"documented_overlap")
    def test_pending(self):
        self.market()
        self.curriculum(status="pending")
        self.assertEqual(self.status(),"pending_validation")
    def test_scope(self):
        self.market()
        self.curriculum()
        self.curriculum("OTHER","validated")
        self.assertEqual(self.status(),"review_needed")
    def test_rejected(self):
        self.market()
        self.curriculum(status="rejected")
        self.assertEqual(self.status(),"review_needed")
    def test_no_observed_demand(self):
        self.market()
        self.curriculum(status="validated")
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-002','ERP','digital')")
        self.db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) VALUES (1,2,'Excel','validated')")
        self.assertEqual(compare(self.db)["skills"][1]["status"],"no_observed_demand")
