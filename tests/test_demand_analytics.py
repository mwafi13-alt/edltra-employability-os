import sqlite3
import unittest
from pathlib import Path
from pipelines.analysis.demand_analytics import report

class DemandTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
        self.db.execute("INSERT INTO sources(name,base_url,terms_reviewed_at,collection_allowed) VALUES ('Demo','https://example.org','2026-01-01',1)")
    def tearDown(self):
        self.db.close()
    def job(self,city="Kénitra",status="validated",maximum=2):
        n=self.db.execute("SELECT COUNT(*) FROM job_ads").fetchone()[0]
        return self.db.execute("""INSERT INTO job_ads(source_id,original_url,title,city,collected_at,published_date,description_original,content_sha256,validation_status,experience_max_years)
        VALUES (1,?,'Demo',?,'2026-01-01','2026-01-01','Excel Excel requis',?,?,?)""",(f"https://example.org/{n}",city,"a"*64,status,maximum)).lastrowid
    def evidence(self,jid,level="required",status="validated",text="Excel"):
        self.db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,requirement_level,extraction_method,validation_status) VALUES (?,1,?,?,'manual',?)",(jid,text,level,status))
    def test_empty(self):
        r=report(self.db)
        self.assertEqual(r["status"],"no_selected_ads")
        self.assertIsNone(r["confirmed_demand"])
    def test_denominator_and_dedup(self):
        j=self.job()
        self.job()
        self.evidence(j)
        self.evidence(j,text="Excel requis")
        r=report(self.db)
        self.assertEqual(r["skills"][0]["observed_ads"],1)
        self.assertEqual(r["skills"][0]["share_of_selected_ads"],0.5)
    def test_conflict(self):
        j=self.job()
        self.evidence(j)
        self.evidence(j,"preferred",text="Excel requis")
        self.assertEqual(report(self.db)["skills"][0]["conflicting"],1)
    def test_pending(self):
        self.evidence(self.job(status="pending"))
        self.evidence(self.job(),status="pending")
        self.assertEqual(report(self.db)["status"],"no_validated_skill_evidence")
    def test_filters(self):
        self.job()
        self.job("Rabat")
        self.job(maximum=None)
        self.assertEqual(report(self.db,"Kenitra",True)["selected_ads"],1)
        self.assertEqual(report(self.db,since="2026-02-01")["selected_ads"],0)
    def test_source_revocation(self):
        self.evidence(self.job())
        self.db.execute("UPDATE sources SET collection_allowed=0")
        self.assertEqual(report(self.db)["selected_ads"],0)
    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            report(self.db,since="2026-02-01",until="2026-01-01")
