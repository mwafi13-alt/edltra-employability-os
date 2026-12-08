import sqlite3
import unittest
from datetime import date
from pipelines.collection.reference_store import initialize
from pipelines.collection.reference_governance import save_permission,revoke,allowed
from pipelines.collection.esco_reference import import_release,search

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        initialize(self.db)
        self.o="http://data.europa.eu/esco/occupation/demo"
        self.s="http://data.europa.eu/esco/skill/demo"
        self.data={"version":"0.0.1","source_url":"https://esco.ec.europa.eu/synthetic","concepts":[{"uri":self.o,"kind":"occupation","labels":{"fr":"Demo métier"}},{"uri":self.s,"kind":"skill","labels":{"fr":"Demo compétence","ar":"مثال"}}],"relations":[{"occupation":self.o,"skill":self.s,"kind":"essential"}]}
    def approve(self):
        save_permission(self.db,{"source_id":"ESCO","method":"download","decision":"approved","reviewer":"synthetic","permission_reference":"synthetic","license":"synthetic","scope":"synthetic","reviewed_on":date.today().isoformat(),"expires_on":date.today().isoformat()})
    def test_denied(self):
        with self.assertRaises(PermissionError):
            import_release(self.db,self.data)
    def test_import_search_repeat(self):
        self.approve()
        self.assertEqual(import_release(self.db,self.data)["concepts"],2)
        self.assertEqual(import_release(self.db,self.data)["status"],"existing")
        self.assertEqual(len(search(self.db,"0.0.1","fr","Demo")),2)
    def test_revoke(self):
        self.approve()
        revoke(self.db,"ESCO","download")
        self.assertFalse(allowed(self.db,"ESCO","download"))
    def test_rollback(self):
        self.approve()
        self.data["relations"][0]["skill"]=self.o
        with self.assertRaises(ValueError):
            import_release(self.db,self.data)
        self.assertEqual(self.db.execute("SELECT count(*) FROM release").fetchone()[0],0)
    def test_conflict(self):
        self.approve()
        import_release(self.db,self.data)
        self.data["concepts"][0]["labels"]["fr"]="Changed"
        with self.assertRaises(ValueError):
            import_release(self.db,self.data)
