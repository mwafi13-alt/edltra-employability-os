import sqlite3
import unittest
from unittest.mock import patch
from pipelines.database.connection import ROOT
from pipelines.collection.curriculum_import import import_curriculum
from pipelines.analysis.curriculum_mapping import propose,summary

class IsolationTests(unittest.TestCase):
    def test_programme_isolation(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript((ROOT/"config/schema.sql").read_text())
        registry={c:{"code":c,"title":"Fictional","duration_years":2} for c in ("DEMO_A","DEMO_B")}
        with patch("pipelines.analysis.programme_registry.load_registry",return_value=registry):
            for code in registry:
                data={"programme":code,"official_source":"Synthetic fixture","expected_hours":{"1":10,"2":10},"units":[{"year":y,"code":"U","title":"Demo","sequences":[{"code":"S","title":"Excel "+code,"hours":10}]} for y in (1,2)]}
                self.assertEqual(import_curriculum(db,data,True)["inserted_sequences"],2)
                self.assertEqual(import_curriculum(db,data,True)["inserted_sequences"],0)
            with db:
                db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
            row={"year":1,"unit_code":"U","sequence_code":"S","skill_code":"DIG-001","evidence_text":"Excel DEMO_A"}
            propose(db,[row],"DEMO_A")
            with self.assertRaises(ValueError):
                propose(db,[row],"DEMO_B")
            self.assertEqual(summary(db,"DEMO_A")["mapping_statuses"],{"pending":1})
            self.assertEqual(summary(db,"DEMO_B")["mapping_statuses"],{})
            self.assertEqual(summary(db,"DEMO_A")["sequences"],2)
            self.assertEqual(summary(db,"DEMO_B")["sequences"],2)
            self.assertEqual(summary(db,"TS_GTL")["sequences"],0)
