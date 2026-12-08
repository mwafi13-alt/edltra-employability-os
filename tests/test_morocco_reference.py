import unittest
from pipelines.collection.morocco_reference import validate_document,propose_mapping

class MoroccoReferenceTests(unittest.TestCase):
    def fixture(self):
        return {"document_id":"DEMO","kind":"REC","title":"Synthetic reference","publisher":"Synthetic publisher","version":"demo","url":"https://example.org/demo","sha256":"a"*64,"occupations":[{"code":"DEMO","title":"Synthetic occupation","page":1,"activities":[{"text":"Synthetic activity","page":2}],"competencies":[{"text":"Synthetic skill","page":3}]}]}
    def test_valid(self):
        self.assertEqual(validate_document(self.fixture())["status"],"pending_review")
    def test_digest(self):
        d=self.fixture()
        d["sha256"]="invalid"
        with self.assertRaises(ValueError):
            validate_document(d)
    def test_duplicate(self):
        d=self.fixture()
        d["occupations"]*=2
        with self.assertRaises(ValueError):
            validate_document(d)
    def test_page(self):
        d=self.fixture()
        d["occupations"][0]["competencies"][0]["page"]=0
        with self.assertRaises(ValueError):
            validate_document(d)
    def test_mapping(self):
        self.assertEqual(propose_mapping(self.fixture(),"TS_GTL","DEMO","Synthetic reason")["status"],"pending_review")
    def test_unknown(self):
        with self.assertRaises(ValueError):
            propose_mapping(self.fixture(),"TS_GTL","UNKNOWN","Synthetic reason")
