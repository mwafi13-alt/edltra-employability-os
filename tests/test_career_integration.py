import sqlite3, unittest
from pipelines.collection import company_intelligence as co
from pipelines.analysis import career_center as c, hr_validation as h
from pipelines.database.career_integration import migrate

class CareerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.legacy=sqlite3.connect(":memory:")
        self.hr=sqlite3.connect(":memory:")
        for db in (self.legacy,self.hr): self.addCleanup(db.close)
        co.initialize(self.legacy)
        c.initialize(self.legacy)
        h.initialize(self.hr)
        cid=co.register(self.legacy,"DEMO-COMPANY","DEMO-CITY","DEMO-SECTOR")
        co.review_company(self.legacy,cid,"validated","DEMO-R","DEMO-REASON")
        fid=h.submit(self.hr,dict(company_ref="DEMO-COMPANY",programme="TS_GTL",kind="internship",subject_ref="DEMO-SUBJECT",statement="DEMO-STATEMENT",evidence_ref="DEMO-E",permission_ref="DEMO-P"))
        h.review(self.hr,fid,"validated","DEMO-R","DEMO-REASON")
        c.plan(self.legacy,"DEMO-I","DEMO-1","DEMO-COMPANY","TS_GTL",1,"2026-06-01","2026-07-01")
        c.advance(self.legacy,"DEMO-I","agreement","DEMO-A","DEMO-E")
        self.args=dict(programme="TS_GTL",students=[("DEMO-1","DEMO-ERP","DEMO-S1")],companies=[("DEMO-C","DEMO-LEGACY","DEMO-C"+str(cid))],enrollments=[("DEMO-EN","DEMO-1")])
    def test_migration(self):
        before=(list(self.legacy.iterdump()),list(self.hr.iterdump()))
        db=migrate(self.legacy,self.hr,**self.args)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT enrollment,company FROM integrated_internship").fetchall(),[("DEMO-EN","DEMO-C")])
        for table in ("company_review","hr_feedback","hr_review","integrated_internship_event"):
            self.assertEqual(db.execute("SELECT count(*) FROM "+table).fetchone()[0],1)
        self.assertEqual(before,(list(self.legacy.iterdump()),list(self.hr.iterdump())))
        copy=sqlite3.connect(":memory:")
        self.addCleanup(copy.close)
        db.backup(copy)
        self.assertEqual(list(db.iterdump()),list(copy.iterdump()))
    def test_missing_company(self):
        self.args["companies"]=[]
        with self.assertRaises(ValueError): migrate(self.legacy,self.hr,**self.args)
    def test_missing_enrollment(self):
        self.args["enrollments"]=[]
        with self.assertRaises(ValueError): migrate(self.legacy,self.hr,**self.args)
    def test_ambiguous_company(self):
        cid=co.register(self.legacy,"DEMO-COMPANY","DEMO-OTHER","DEMO-SECTOR")
        self.args["companies"].append(("DEMO-C2","DEMO-LEGACY","DEMO-C"+str(cid)))
        with self.assertRaises(ValueError): migrate(self.legacy,self.hr,**self.args)
