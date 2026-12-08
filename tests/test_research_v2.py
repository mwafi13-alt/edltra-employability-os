import unittest
from pipelines.collection.research_v2 import rehearsal

class ResearchV2Tests(unittest.TestCase):
    def test_persistent_workflow(self):
        result=rehearsal()
        self.assertEqual(result["before"]["selected_ads"],1)
        self.assertEqual(result["after"]["selected_ads"],0)
        self.assertFalse(result["operational_authorized"])
        self.assertIsNone(result["gap"]["confirmed_gaps"])
