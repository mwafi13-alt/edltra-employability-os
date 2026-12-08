import copy,json,sqlite3,unittest
from pathlib import Path
from pipelines.analysis.virtual_enterprise import validate_mission,review_artifacts,learning_proposal,collaboration
ROOT=Path(__file__).resolve().parents[1]
class VirtualTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.db.executemany("INSERT INTO skills(code,label,category) VALUES (?,?,?)",[("TEC-002","Inventaire","technical"),("DIG-001","Excel","digital")])
        self.m=json.loads((ROOT/"config/virtual_enterprise.json").read_text())["missions"][0]
    def tearDown(self):
        self.db.close()
    def test_draft(self):
        self.assertFalse(validate_mission(self.db,self.m)["market_validated"])
    def test_approved_denied(self):
        self.m["status"]="approved"
        with self.assertRaises(ValueError): validate_mission(self.db,self.m)
    def test_unknown_skill(self):
        self.m["rubric"][0]["skill"]="BAD"
        with self.assertRaises(ValueError): validate_mission(self.db,self.m)
    def test_deliverable(self):
        self.m["rubric"][0]["deliverable"]="BAD"
        with self.assertRaises(ValueError): validate_mission(self.db,self.m)
    def test_review(self):
        rows=review_artifacts(self.db,self.m,[{"skill":"TEC-002","artifact_ref":"demo","observation":"synthetic","proposed_level":2}])
        self.assertFalse(rows[0]["certified"])
    def test_learning(self):
        r=learning_proposal("GTL-M01",["demo"],"Review exercise","accuracy")
        self.assertIsNone(r["outcome"])
        self.assertEqual(r["decision_status"],"not_decided")
    def test_handoff(self):
        other=copy.deepcopy(self.m)
        other["code"]="GTL-M02"
        self.assertFalse(collaboration(self.db,[self.m,other],[{"from":"GTL-M01","to":"GTL-M02","deliverable":"Tableau des écarts"}])["integration_executed"])
    def test_bad_handoff(self):
        other=copy.deepcopy(self.m)
        other["code"]="GTL-M02"
        with self.assertRaises(ValueError): collaboration(self.db,[self.m,other],[{"from":"GTL-M01","to":"GTL-M02","deliverable":"BAD"}])
