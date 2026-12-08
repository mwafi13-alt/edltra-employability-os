import unittest
from pipelines.analysis.programme_registry import validate_registry,require_programme

class RegistryTests(unittest.TestCase):
    def test_generic(self):
        r=validate_registry({"programmes":[{"code":"DEMO_A","title":"Fictional programme","duration_years":2}]})
        self.assertEqual(require_programme("DEMO_A",r),"DEMO_A")
    def test_unknown(self):
        with self.assertRaises(ValueError):
            require_programme("DEMO_B",{})
    def test_duplicate(self):
        row={"code":"DEMO_A","title":"Fictional programme","duration_years":2}
        with self.assertRaises(ValueError):
            validate_registry({"programmes":[row,row]})
    def test_legacy(self):
        self.assertEqual(require_programme("TS_GTL",{}),"TS_GTL")
