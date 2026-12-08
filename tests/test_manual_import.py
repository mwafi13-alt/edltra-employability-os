import unittest
from pipelines.database.connection import ROOT, connect
from pipelines.collection.manual_import import register_source, import_job, audit

class ManualImportTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.sid=register_source(self.db,"fixture","https://example.invalid")
    def approve_fixture(self):
        with self.db:
            self.db.execute("UPDATE sources SET collection_allowed=1,terms_reviewed_at='2000-01-01' WHERE id=?",(self.sid,))
    def test_denied(self):
        with self.assertRaises(PermissionError):
            import_job(self.db,self.sid,"https://example.invalid/a","fixture","fixture")
    def test_import_and_duplicates(self):
        self.approve_fixture()
        import_job(self.db,self.sid,"https://example.invalid/a","fixture","fixture")
        for url,desc in [("https://example.invalid/a","other"),("https://example.invalid/b","fixture")]:
            with self.assertRaises(ValueError):
                import_job(self.db,self.sid,url,"fixture",desc)
        self.assertEqual(audit(self.db),{"jobs":1,"invalid_hash_ids":[],"statuses":{"pending":1}})
    def test_wrong_host(self):
        self.approve_fixture()
        with self.assertRaises(ValueError):
            import_job(self.db,self.sid,"https://other.invalid/a","fixture","fixture")
    def test_blank(self):
        self.approve_fixture()
        with self.assertRaises(ValueError):
            import_job(self.db,self.sid,"https://example.invalid/a","fixture"," ")
