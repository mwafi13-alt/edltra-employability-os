import sqlite3
import unittest
from pipelines.database.connection import ROOT
from pipelines.extraction.job_competencies import rule_candidates,model_prompt,parse_model_output,store_candidates,review

class JobCompetencyTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.addCleanup(self.db.close)
        with self.db:
            self.db.execute("INSERT INTO sources(id,name,base_url,terms_reviewed_at,collection_allowed) VALUES (1,'fixture','https://example.invalid','fixture',1)")
            self.db.execute("INSERT INTO skills(id,code,label,category) VALUES (1,'DIG-001','Excel','digital')")
            self.db.execute("INSERT INTO job_ads(id,source_id,original_url,title,description_original,collected_at,content_sha256,validation_status) VALUES (1,1,'https://example.invalid/1','Fixture','Excel requis','fixture',?,'validated')",("a"*64,))
        self.row={"skill_code":"DIG-001","evidence_text":"Excel","requirement_level":"unknown"}
    def test_rules(self):
        self.assertEqual(rule_candidates(self.db,1),[self.row])
    def test_prompt(self):
        self.assertIn("Excel requis",model_prompt(self.db,1))
        self.assertEqual(parse_model_output("[]"),[])
    def test_invalid_output(self):
        with self.assertRaises(ValueError):
            parse_model_output("{}")
    def test_repeat(self):
        self.assertEqual(store_candidates(self.db,1,[self.row],"rule"),1)
        self.assertEqual(store_candidates(self.db,1,[self.row],"rule"),0)
    def test_rollback(self):
        with self.assertRaises(ValueError):
            store_candidates(self.db,1,[self.row,dict(self.row,evidence_text="invented")],"local_llm")
        self.assertEqual(self.db.execute("SELECT count(*) FROM job_skills").fetchone()[0],0)
    def test_review(self):
        store_candidates(self.db,1,[self.row],"rule")
        review(self.db,1,"validated","fixture","fixture")
        self.assertEqual(self.db.execute("SELECT validation_status FROM job_skills").fetchone()[0],"validated")
        self.assertEqual(self.db.execute("SELECT count(*) FROM validation_log").fetchone()[0],1)
    def test_unvalidated_job(self):
        with self.db:
            self.db.execute("UPDATE job_ads SET validation_status='pending'")
        with self.assertRaises(ValueError):
            rule_candidates(self.db,1)
