import unittest,sqlite3,json
from datetime import date,timedelta
from pipelines.collection.source_gateway import check,readiness
from pipelines.collection.source_qualification import registry

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.jobs=sqlite3.connect(":memory:")
        self.refs=sqlite3.connect(":memory:")
        self.jobs.execute("CREATE TABLE sources(id,base_url,collection_allowed,terms_reviewed_at)")
        self.refs.execute("CREATE TABLE permission(source_id,method,record)")
        self.source=next(k for k,v in registry().items() if v["type"]=="jobs")
        self.url=registry()[self.source]["url"]
        self.jobs.execute("INSERT INTO sources VALUES (1,?,1,?)",(self.url,date.today().isoformat()))
        self.record={"source_id":self.source,"method":"manual","decision":"approved","reviewer":"DEMO-A","permission_reference":"DEMO-P","license":"synthetic","scope":"job_research","reviewed_on":date.today().isoformat(),"expires_on":date.today().isoformat()}
    def tearDown(self):
        self.jobs.close()
        self.refs.close()
    def save(self):
        self.refs.execute("INSERT INTO permission VALUES (?,'manual',?)",(self.source,json.dumps(self.record)))
    def check(self,url=None):
        return check(self.jobs,self.refs,1,self.source,url or self.url,"job_research")
    def test_both(self):
        self.save()
        self.assertTrue(self.check())
    def test_missing(self):
        self.assertFalse(self.check())
    def test_revoked(self):
        self.save()
        self.refs.execute("DELETE FROM permission")
        self.assertFalse(self.check())
    def test_expired(self):
        self.record["expires_on"]=(date.today()-timedelta(days=1)).isoformat()
        self.save()
        self.assertFalse(self.check())
    def test_scope(self):
        self.record["scope"]="other"
        self.save()
        self.assertFalse(self.check())
    def test_legacy_denied(self):
        self.save()
        self.jobs.execute("UPDATE sources SET collection_allowed=0")
        self.assertFalse(self.check())
    def test_host(self):
        self.save()
        self.assertFalse(self.check("https://example.invalid/"))
    def test_gate(self):
        self.assertFalse(readiness()["collection_authorized"])
