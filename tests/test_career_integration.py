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
    def offer_fixture(self):
        from pipelines.analysis import opportunity_management as o
        o.initialize(self.legacy)
        cid=self.legacy.execute("SELECT id FROM company").fetchone()[0]
        fid=self.hr.execute("SELECT id FROM feedback").fetchone()[0]
        o.register(self.legacy,self.hr,"DEMO-O",cid,fid,"TS_GTL","internship",1)
        o.reserve(self.legacy,self.hr,"DEMO-O","DEMO-1","DEMO-R")
        return cid
    def test_offer_preserved(self):
        self.offer_fixture()
        db=migrate(self.legacy,self.hr,**self.args)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT capacity,eligible FROM integrated_offer").fetchall(),[(1,1)])
        self.assertEqual(db.execute("SELECT enrollment FROM integrated_reservation").fetchall(),[("DEMO-EN",)])
    def test_revoked_offer_preserved(self):
        cid=self.offer_fixture()
        co.review_company(self.legacy,cid,"rejected","DEMO-R","DEMO-REASON")
        db=migrate(self.legacy,self.hr,**self.args)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT status FROM legacy_company").fetchone(),("rejected",))
        self.assertEqual(db.execute("SELECT eligible FROM integrated_offer").fetchone(),(0,))
        self.assertEqual(db.execute("SELECT count(*) FROM integrated_reservation").fetchone(),(1,))
    def test_overbooking(self):
        self.offer_fixture()
        self.args["students"].append(("DEMO-2","DEMO-ERP","DEMO-S2"))
        self.args["enrollments"].append(("DEMO-EN2","DEMO-2"))
        with self.legacy:
            self.legacy.execute("INSERT INTO career_reservation VALUES ('DEMO-O','DEMO-2','DEMO-R')")
        with self.assertRaises(ValueError): migrate(self.legacy,self.hr,**self.args)
    def test_signal_and_proposal(self):
        from datetime import date
        cid=self.legacy.execute("SELECT id FROM company").fetchone()[0]
        today=date.today().isoformat()
        obs=dict(source_id="LE_MATIN",url="https://lematin.ma/synthetic",published_on="2026-01-01",kind="investment_announcement",geography="DEMO-CITY",sector="DEMO-SECTOR",summary="DEMO-SUMMARY",reference="DEMO-REF")
        permission=dict(source_id="LE_MATIN",method="manual",decision="approved",reviewer="synthetic",permission_reference="synthetic",license="synthetic",scope="synthetic",reviewed_on=today,expires_on=today)
        sid=co.record_signal(self.legacy,cid,obs,permission)
        co.propose(self.legacy,cid,sid,"TS_GTL","internship","DEMO-REASON")
        db=migrate(self.legacy,self.hr,**self.args)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT observation FROM integrated_signal").fetchall(),self.legacy.execute("SELECT observation FROM signal").fetchall())
        self.assertEqual(db.execute("SELECT signal_id FROM integrated_proposal").fetchone(),(sid,))
