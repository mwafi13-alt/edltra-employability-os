import unittest,sqlite3,tempfile
from pathlib import Path
from pipelines.analysis.learning_register import initialize,append,trace,open_demo,STAGES

PAYLOADS=[
 {"source_ref":"DEMO-SOURCE","observation":"Synthetic assessment"},
 {"reason":"Fixture reviewed"},
 {"hypothesis":"Practice helps","metric":"score","baseline":2,"target":3,"direction":"increase","population":"Demo cohort","measurement_plan":"Same rubric"},
 {"reason":"Fixture approved"},
 {"description":"Simulated practice","owner_ref":"DEMO-OWNER"},
 {"actual":2,"measurement_ref":"DEMO-MEASURE","limitations":"Synthetic only"},
 {"interpretation":"Target missed","next_step":"adapt"}]
def populate(db,n=7):
    for i in range(n):
        append(db,"DEMO-CYCLE",STAGES[i],f"DEMO-A{i}",PAYLOADS[i])

class LearningTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        initialize(self.db)
    def tearDown(self):
        self.db.close()
    def test_full(self):
        populate(self.db)
        r=trace(self.db,"DEMO-CYCLE")
        self.assertEqual(len(r["events"]),7)
        self.assertFalse(r["target_met"])
        self.assertIsNone(r["causal_impact"])
    def test_skip(self):
        with self.assertRaises(ValueError):
            append(self.db,"DEMO-CYCLE","action","DEMO-A",PAYLOADS[4])
    def test_independent(self):
        populate(self.db,1)
        with self.assertRaises(ValueError):
            append(self.db,"DEMO-CYCLE","validated","DEMO-A0",PAYLOADS[1])
    def test_no_update(self):
        populate(self.db,1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE event SET actor='DEMO-X'")
    def test_no_delete(self):
        populate(self.db,1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM event")
    def test_duplicate(self):
        populate(self.db,1)
        with self.assertRaises(ValueError): populate(self.db,1)
    def test_no_outcome(self):
        populate(self.db,5)
        self.assertIsNone(trace(self.db,"DEMO-CYCLE")["target_met"])
    def test_real_ref(self):
        with self.assertRaises(ValueError):
            append(self.db,"REAL","evidence","DEMO-A",PAYLOADS[0])
    def test_persistence_restore(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"learning-demo.sqlite3"
            db=open_demo(p)
            populate(db)
            expected=trace(db,"DEMO-CYCLE")
            db.close()
            db=open_demo(p)
            restored=sqlite3.connect(":memory:")
            try:
                db.backup(restored)
                initialize(restored)
                self.assertEqual(trace(restored,"DEMO-CYCLE"),expected)
            finally:
                db.close()
                restored.close()
