import unittest
import test_career_integration as ct
import test_mission_workflow as mt
from pipelines.analysis import cbe
from pipelines.database import learning_integration as li

class LearningIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.c=ct.CareerIntegrationTests("test_migration")
        self.m=mt.MissionWorkflowTests("test_chain")
        self.addCleanup(self.c.doCleanups)
        self.addCleanup(self.m.doCleanups)
        self.c.setUp()
        self.m.setUp()
    def migrate(self,rows=None):
        db=li.migrate(self.c.legacy,self.c.hr,self.m.db,**self.c.args,observations=rows or [])
        self.addCleanup(db.close)
        return db
    def test_missions_and_profile(self):
        self.m.test_assessment()
        db=self.migrate()
        self.assertEqual(db.execute("SELECT enrollment FROM integrated_delivery").fetchone(),("DEMO-EN",))
        self.assertEqual(li.profile(db,"TS_GTL","DEMO-1"),cbe.profile(self.m.db,"TS_GTL","DEMO-1"))
    def test_revoked_mapping(self):
        self.m.test_assessment()
        with self.m.db:
            self.m.db.execute("UPDATE curriculum_skills SET validation_status='rejected'")
        db=self.migrate()
        self.assertTrue(all(not s["history"] for s in li.profile(db,"TS_GTL","DEMO-1")["skills"]))
    def test_outcomes(self):
        db=self.migrate([dict(subject="DEMO-1",month=3,status="employed",review_status="validated",evidence_ref="DEMO-E")])
        r=li.outcomes(db,"TS_GTL")
        self.assertEqual(r["checkpoints"][0]["documented_employment"]["value"],1)
        self.assertEqual(r["checkpoints"][1]["counts"]["unknown"],1)
    def test_missing_delivery_enrollment(self):
        self.m.deliver(self.m.m[0])
        self.c.args["enrollments"]=[]
        with self.assertRaises(ValueError): self.migrate()
    def test_unknown_outcome_subject(self):
        with self.assertRaises(ValueError):
            self.migrate([dict(subject="DEMO-2",month=3,status="employed",review_status="validated",evidence_ref="DEMO-E")])
