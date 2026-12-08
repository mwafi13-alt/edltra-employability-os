import unittest
import sqlite3
from pipelines.database.connection import ROOT, connect
from pipelines.database.validate import validate

class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT / "config/schema.sql").read_text(encoding="utf-8"))

    def test_schema(self):
        validate(self.db)

    def test_empty(self):
        for table in ("job_ads", "skills", "employer_feedback"):
            self.assertEqual(self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    def test_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO mission_skills VALUES (1,1,'test')")

    def test_source_permission(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO sources(name,base_url,collection_allowed) VALUES ('test','https://example.invalid',1)")

    def test_skill_category(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO skills(code,label,category) VALUES ('test','test','invalid')")

    def test_evidence(self):
        # Synthetic fixtures only, in memory, never research data.
        self.db.execute("INSERT INTO sources(id,name,base_url) VALUES (1,'fixture','https://example.invalid')")
        self.db.execute("INSERT INTO job_ads(id,source_id,original_url,title,collected_at,description_original,content_sha256) VALUES (1,1,'https://example.invalid/test','fixture','2000-01-01','fixture evidence',?)", ('a'*64,))
        self.db.execute("INSERT INTO skills(id,code,label,category) VALUES (1,'fixture','fixture','technical')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,extraction_method) VALUES (1,1,'absent','manual')")
        self.db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,extraction_method) VALUES (1,1,'fixture evidence','manual')")
        self.assertEqual(self.db.execute("SELECT validation_status FROM job_skills").fetchone(), ('pending',))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE job_ads SET description_original='changed' WHERE id=1")

if __name__ == "__main__":
    unittest.main()
