import json,sqlite3,unittest
from pipelines.database.connection import ROOT
from pipelines.analysis import mission_workflow as w,cbe

class MissionWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT/"config/schema.sql").read_text())
        self.m=json.loads((ROOT/"config/virtual_enterprise.json").read_text())["missions"]
        codes=sorted({r["skill"] for m in self.m for r in m["rubric"]})
        with self.db:
            self.db.executemany("INSERT INTO skills(code,label,category) VALUES (?,?,'technical')",[(s,s) for s in codes])
            self.db.execute("INSERT INTO curriculum_units VALUES (1,'TS_GTL',1,'FIX','Fixture','fictional')")
            self.db.execute("INSERT INTO curriculum_sequences VALUES (1,1,'S1','Fixture sequence',10)")
            self.db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) SELECT 1,id,'Fixture','validated' FROM skills")
        cbe.initialize(self.db)
        w.initialize(self.db)
        w.start(self.db,"DEMO-RUN",self.m)
    def deliver(self,m):
        w.deliver(self.db,"DEMO-RUN",m["code"],"DEMO-1",{d:f"DEMO-F{i}-{m['code']}" for i,d in enumerate(m["deliverables"])})
    def test_chain(self):
        for m in self.m: self.deliver(m)
        self.assertEqual(w.report(self.db,"DEMO-RUN")["delivered"],8)
        self.assertIsNone(w.report(self.db,"DEMO-RUN")["next"])
    def test_skip(self):
        with self.assertRaises(ValueError): self.deliver(self.m[1])
    def test_incomplete(self):
        with self.assertRaises(ValueError): w.deliver(self.db,"DEMO-RUN",self.m[0]["code"],"DEMO-1",{})
    def test_assessment(self):
        m=self.m[0]; r=m["rubric"][0]
        cbe.rubric(self.db,"DEMO-RUB","TS_GTL",1,r["skill"],r["target_level"],m["title"],r["criterion"],"DEMO-A","DEMO-R")
        self.deliver(m)
        w.submit_assessment(self.db,"DEMO-RUN",m["code"],r["skill"],"DEMO-RUB","DEMO-T","DEMO-S")
        cbe.review(self.db,"DEMO-T","DEMO-R","validated","Fixture")
        row=next(s for s in cbe.profile(self.db,"TS_GTL","DEMO-1")["skills"] if s["skill"]==r["skill"])
        self.assertEqual(row["history"][0]["status"],"validated")
        self.assertEqual(row["simulated_level"],0)
    def test_real_ref(self):
        with self.assertRaises(PermissionError): w.deliver(self.db,"DEMO-RUN",self.m[0]["code"],"real",{})
