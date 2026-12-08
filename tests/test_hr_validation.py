import sqlite3,unittest
from pipelines.analysis.hr_validation import initialize,submit,review,dashboard,decision_proposal
class HRTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        initialize(self.db)
        self.r={"company_ref":"DEMO","programme":"TS_GTL","kind":"mission","subject_ref":"GTL-M01","statement":"Synthetic test only","evidence_ref":"demo-evidence","permission_ref":"demo-permission"}
    def tearDown(self):
        self.db.close()
    def test_empty(self):
        self.assertIsNone(dashboard(self.db)["confirmed_market_demand"])
    def test_repeat(self):
        self.assertEqual(submit(self.db,self.r),submit(self.db,self.r))
        self.assertEqual(dashboard(self.db)["counts"]["pending"],1)
    def test_permission(self):
        self.r["permission_ref"]=""
        with self.assertRaises(ValueError): submit(self.db,self.r)
    def test_kind(self):
        self.r["kind"]="unknown"
        with self.assertRaises(ValueError): submit(self.db,self.r)
    def test_review(self):
        i=submit(self.db,self.r)
        review(self.db,i,"validated","pedagogical_reviewer","synthetic review")
        self.assertEqual(dashboard(self.db)["validated_by_kind"]["mission"],1)
        self.assertEqual(decision_proposal(self.db,i)["decision_status"],"not_decided")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM review").fetchone()[0],1)
    def test_pending(self):
        with self.assertRaises(ValueError): decision_proposal(self.db,submit(self.db,self.r))
    def test_rejected(self):
        i=submit(self.db,self.r)
        review(self.db,i,"rejected","reviewer","synthetic rejection")
        with self.assertRaises(ValueError): decision_proposal(self.db,i)
    def test_repeat_review(self):
        i=submit(self.db,self.r)
        review(self.db,i,"validated","reviewer","test")
        with self.assertRaises(ValueError): review(self.db,i,"rejected","reviewer","test")
