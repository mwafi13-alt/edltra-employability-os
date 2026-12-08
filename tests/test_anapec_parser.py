import unittest
from pipelines.collection.anapec_parser import parse_search

class AnapecParserTests(unittest.TestCase):
    def test_detail_deduplication(self):
        path = "/sigec-app-rv/fr/entreprises/bloc_offre_home/999/resultat_recherche"
        result = parse_search(f'<a href="{path}">fixture</a><a href="{path}#x">fixture</a>')
        self.assertEqual(len(result["jobs"]), 1)
        self.assertEqual(result["jobs"][0]["external_job_id"], "999")

    def test_pagination(self):
        result = parse_search('<a href="/sigec-app-rv/chercheurs/resultat_recherche/page:2/tout:all/language:fr">2</a>')
        self.assertEqual(result["pages"][0]["page"], 2)

    def test_external_and_invalid_links(self):
        path = "/sigec-app-rv/fr/entreprises/bloc_offre_home/999/resultat_recherche"
        result = parse_search(f'<a href="https://evil.invalid{path}">x</a><a href="http://www.anapec.org{path}">x</a><a href="{path}?x=1">x</a>')
        self.assertEqual(result["jobs"], [])
        self.assertEqual(result["status"], "unverified_empty")

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            parse_search("x" * 5_000_001)
