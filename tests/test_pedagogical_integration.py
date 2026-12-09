import unittest
import test_career_integration as career_tests
import test_cbe as cbe_tests
from pipelines.database.pedagogical_integration import integrate

class PedagogicalTests(unittest.TestCase):
    def setUp(self):
        self.c=career_tests.CareerIntegrationTests("test_migration")
        self.b=cbe_tests.CBETests("test_end_to_end")
        self.addCleanup(self.c.doCleanups)
        self.addCleanup(self.b.doCleanups)
        self.c.setUp()
        self.b.setUp()
        self.b.attempt()
    def migrate(self):
        db=integrate(self.c.legacy,self.c.hr,self.b.db,**self.c.args)
        self.addCleanup(db.close)
        return db
    def test_pending(self):
        db=self.migrate()
        self.assertEqual(db.execute("SELECT enrollment FROM evidence").fetchone(),("DEMO-EN",))
        self.assertEqual(db.execute("SELECT count(*) FROM evidence_review").fetchone(),(0,))
    def test_validated(self):
        from pipelines.analysis import cbe
        cbe.review(self.b.db,"DEMO-T1","DEMO-R","validated","Correct")
        before=list(self.b.db.iterdump())
        db=self.migrate()
        self.assertEqual(db.execute("SELECT decision FROM evidence_review").fetchone(),("validated",))
        self.assertEqual(db.execute("SELECT reason FROM pedagogical_review").fetchone(),("Correct",))
        self.assertEqual(before,list(self.b.db.iterdump()))
    def test_rejected(self):
        from pipelines.analysis import cbe
        cbe.review(self.b.db,"DEMO-T1","DEMO-R","rejected","Incorrect")
        self.assertEqual(self.migrate().execute("SELECT decision FROM evidence_review").fetchone(),("rejected",))
    def test_missing_student(self):
        from pipelines.analysis import cbe
        cbe.submit(self.b.db,"DEMO-T2","DEMO-RUB1","DEMO-2","classroom","DEMO-F2","DEMO-S")
        with self.assertRaises(ValueError): self.migrate()
    def test_mapping_preserved(self):
        with self.b.db:
            self.b.db.execute("UPDATE curriculum_skills SET validation_status='rejected'")
        self.assertEqual(self.migrate().execute("SELECT status FROM pedagogical_mapping").fetchone(),("rejected",))
