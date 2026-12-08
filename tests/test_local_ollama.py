import unittest
from unittest.mock import patch
from pipelines.extraction.local_ollama import check_candidates,benchmark,MODEL

class LabTests(unittest.TestCase):
    def test_evidence(self):
        self.assertEqual(check_candidates('[{"skill_code":"DIG-001","evidence_text":"Excel","requirement_level":"required"}]',"Excel exigé"),{"DIG-001"})
    def test_invented(self):
        with self.assertRaises(ValueError):
            check_candidates('[{"skill_code":"DIG-001","evidence_text":"invented","requirement_level":"required"}]',"Excel")
    def test_unknown(self):
        with self.assertRaises(ValueError):
            check_candidates('[{"skill_code":"UNKNOWN","evidence_text":"Excel","requirement_level":"required"}]',"Excel")
    @patch("pipelines.extraction.local_ollama.request")
    def test_missing_model(self,request):
        request.return_value={"models":[]}
        with self.assertRaises(RuntimeError):
            benchmark()
        self.assertEqual(request.call_count,1)
    @patch("pipelines.extraction.local_ollama.request")
    def test_benchmark_failure(self,request):
        request.side_effect=[{"models":[{"name":MODEL}]}]+[{"done":True,"response":'{"candidates":[]}'}]*3
        self.assertFalse(benchmark()["all_pass"])
