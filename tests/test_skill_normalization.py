import unittest
from pipelines.extraction.skill_normalization import mentions
from pipelines.extraction.multilingual_benchmark import score,metrics,CASES

class NormalizationTests(unittest.TestCase):
    def test_multilingual(self):
        text="Suivi des stocks; inventory management; إدارة المخزون"
        rows=mentions(text,{"TEC-001":"Gestion de stock"})
        self.assertEqual(len(rows),3)
        for row in rows:
            self.assertEqual(text[row["start"]:row["end"]],row["evidence_text"])
    def test_negation_not_requirement(self):
        row=mentions("Excel non requis",{"DIG-001":"Excel"})[0]
        self.assertEqual(row["status"],"unreviewed_mention")
        self.assertNotIn("requirement_level",row)
    def test_boundary(self):
        self.assertEqual(mentions("Excelled",{"DIG-001":"Excel"}),[])
    def test_unknown(self):
        self.assertEqual(mentions("Excel",{}),[])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            mentions(None,{})
    def test_benchmark_cases(self):
        self.assertEqual(len(CASES),34)
        self.assertEqual(sum(c[0]=="en" for c in CASES),4)
    def test_fabricated_evidence(self):
        with self.assertRaises(ValueError):
            score('{"candidates":[{"skill_code":"DIG-001","evidence_text":"invented","requirement_level":"required"}]}',"Excel",{"DIG-001":"Excel"},{})
    def test_metrics(self):
        r={"expected":{"DIG-001":"required"},"actual":{"DIG-001":"required"},"valid":True,"category":"injection"}
        self.assertTrue(metrics([r])["pass"])
        self.assertFalse(metrics([{**r,"actual":{}}])["pass"])
