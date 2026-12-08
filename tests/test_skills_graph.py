import sqlite3
import unittest
from pathlib import Path
from pipelines.analysis.skills_graph import build,summary

class GraphTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript((Path(__file__).resolve().parents[1]/"config/schema.sql").read_text())
        self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
    def tearDown(self):
        self.db.close()
    def test_empty(self):
        g=build(self.db)
        self.assertEqual(summary(g)["nodes"],{"programme":1,"skill":1})
        self.assertEqual(g["edges"],[])
        self.assertIsNone(g["confirmed_gaps"])
    def test_curriculum_scope_and_status(self):
        for programme in ("TS_GTL","OTHER"):
            uid=self.db.execute("INSERT INTO curriculum_units(programme_code,academic_year,unit_code,title,official_source) VALUES (?,1,'U1','Demo','synthetic')",(programme,)).lastrowid
            seq=self.db.execute("INSERT INTO curriculum_sequences(unit_id,sequence_code,title,official_hours) VALUES (?,'S1','Excel',10)",(uid,)).lastrowid
            self.db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) VALUES (?,1,'Excel',?)",(seq,"pending" if programme=="TS_GTL" else "validated"))
        g=build(self.db)
        self.assertEqual(summary(g)["nodes"]["unit"],1)
        self.assertNotIn("teaches",summary(g)["edges"])
        self.db.execute("UPDATE curriculum_skills SET validation_status='validated'")
        self.assertEqual(summary(build(self.db))["edges"]["teaches"],1)
    def test_market_gate(self):
        self.db.execute("INSERT INTO sources(name,base_url,terms_reviewed_at,collection_allowed) VALUES ('Demo','https://example.org','2026-01-01',1)")
        self.db.execute("INSERT INTO job_ads(source_id,original_url,title,collected_at,description_original,content_sha256,validation_status) VALUES (1,'https://example.org/demo','Demo','2026-01-01','Excel',?,'validated')",("a"*64,))
        self.db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,requirement_level,extraction_method,validation_status) VALUES (1,1,'Excel','required','manual','validated')")
        self.assertEqual(summary(build(self.db))["edges"]["observed_requirement"],1)
        self.db.execute("UPDATE sources SET collection_allowed=0")
        self.assertNotIn("observed_requirement",summary(build(self.db))["edges"])
    def test_endpoints(self):
        g=build(self.db)
        ids={n["id"] for n in g["nodes"]}
        self.assertTrue(all(e["source"] in ids and e["target"] in ids for e in g["edges"]))
