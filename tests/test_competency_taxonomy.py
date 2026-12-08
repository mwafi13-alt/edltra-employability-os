import unittest
from pipelines.analysis.competency_taxonomy import load_taxonomy, validate_taxonomy

class TaxonomyTests(unittest.TestCase):
    def test_catalogue(self):
        result=validate_taxonomy(load_taxonomy())
        self.assertEqual(result["skills"],36)
        self.assertFalse(result["employer_validated"])
    def test_duplicate(self):
        data=load_taxonomy()
        data["skills"].append(data["skills"][0].copy())
        with self.assertRaises(ValueError):
            validate_taxonomy(data)
    def test_invalid_category(self):
        data=load_taxonomy()
        data["skills"][0]["category"]="invalid"
        with self.assertRaises(ValueError):
            validate_taxonomy(data)
    def test_invalid_status(self):
        data=load_taxonomy()
        data["status"]="validated"
        with self.assertRaises(ValueError):
            validate_taxonomy(data)
