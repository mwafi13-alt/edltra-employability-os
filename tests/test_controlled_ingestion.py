import unittest,json,tempfile
from pathlib import Path
from datetime import date
from pipelines.collection.controlled_ingestion import create_lab,ingest
from pipelines.collection.manual_import import register_source,import_job
from pipelines.collection.source_qualification import registry
from pipelines.analysis.security_policy import DemoPrincipal
from pipelines.database.connection import connect,ROOT

class IngestionTests(unittest.TestCase):
    def setUp(self):
        self.db=create_lab()
        self.addCleanup(self.db.close)
        self.source=next(k for k,v in registry().items() if v["type"]=="jobs")
        self.url=registry()[self.source]["url"]
        self.sid=register_source(self.db,"fixture",self.url)
        today=date.today().isoformat()
        record=dict(source_id=self.source,method="manual",decision="approved",reviewer="DEMO-R",permission_reference="DEMO-P",license="synthetic",scope="job_research",reviewed_on=today,expires_on=today)
        with self.db:
            self.db.execute("UPDATE sources SET collection_allowed=1,terms_reviewed_at=?",(today,))
            self.db.execute("INSERT INTO permission VALUES (?,'manual',?)",(self.source,json.dumps(record)))
        self.actor=DemoPrincipal("DEMO-A",frozenset({"analyst"}),frozenset({"TS_GTL"}))
    def run_import(self):
        return ingest(self.db,self.actor,self.sid,self.source,self.url,"DEMO-title","DEMO-description")
    def test_provenance(self):
        job=self.run_import()
        self.assertEqual(self.db.execute("SELECT job_id FROM ingestion_provenance").fetchone(),(job,))
        self.assertEqual(self.db.execute("SELECT validation_status FROM job_ads").fetchone(),("pending",))
    def test_revocation(self):
        with self.db: self.db.execute("DELETE FROM permission")
        with self.assertRaises(PermissionError): self.run_import()
        self.assertEqual(self.db.execute("SELECT count(*) FROM job_ads").fetchone(),(0,))
    def test_duplicate(self):
        self.run_import()
        with self.assertRaises(ValueError): self.run_import()
    def test_role(self):
        self.actor=None
        with self.assertRaises(PermissionError): self.run_import()
    def test_atomic(self):
        self.db.execute("DROP TABLE ingestion_provenance")
        with self.assertRaises(Exception): self.run_import()
        self.assertEqual(self.db.execute("SELECT count(*) FROM job_ads").fetchone(),(0,))
    def test_persistent_legacy_denied(self):
        with tempfile.TemporaryDirectory() as d:
            db=connect(Path(d)/"fixture.sqlite3")
            try:
                db.executescript((ROOT/"config/schema.sql").read_text())
                sid=register_source(db,"fixture",self.url)
                with db: db.execute("UPDATE sources SET collection_allowed=1,terms_reviewed_at='2000-01-01'")
                with self.assertRaises(PermissionError): import_job(db,sid,self.url,"fixture","fixture")
            finally: db.close()
