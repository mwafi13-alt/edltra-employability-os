import sqlite3
import unittest
from pipelines.database.integration_rehearsal import rehearse

class IntegrationTests(unittest.TestCase):
    def fixture(self):
        return dict(programme="TS_GTL",students=[("DEMO-1","DEMO-ERP","DEMO-S1"),("DEMO-1","DEMO-LMS","DEMO-U1")],
            companies=[("DEMO-C","DEMO-CRM","DEMO-C1")],enrollments=[("DEMO-EN","DEMO-1")],
            evidence=[("DEMO-E","DEMO-EN","DEMO-F","DEMO-A")],
            reviews=[("DEMO-E","DEMO-A","DEMO-R","validated")])
    def test_reopen(self):
        r=rehearse(**self.fixture())
        self.assertTrue(r["reopened_equal"])
        self.assertEqual(r["counts"]["student"],1)
        self.assertEqual(r["counts"]["student_identity"],2)
        self.assertFalse(r["operational_authorized"])
    def test_duplicate_external(self):
        f=self.fixture()
        f["students"].append(("DEMO-2","DEMO-ERP","DEMO-S1"))
        with self.assertRaises(sqlite3.IntegrityError): rehearse(**f)
    def test_orphan(self):
        f=self.fixture()
        f["enrollments"]=[("DEMO-EN","DEMO-2")]
        with self.assertRaises(sqlite3.IntegrityError): rehearse(**f)
    def test_self_review(self):
        f=self.fixture()
        f["reviews"]=[("DEMO-E","DEMO-A","DEMO-A","validated")]
        with self.assertRaises(sqlite3.IntegrityError): rehearse(**f)
    def test_wrong_author(self):
        f=self.fixture()
        f["reviews"]=[("DEMO-E","DEMO-B","DEMO-R","validated")]
        with self.assertRaises(sqlite3.IntegrityError): rehearse(**f)
    def test_real_reference(self):
        f=self.fixture()
        f["students"]=[("real","DEMO-ERP","DEMO-S1")]
        with self.assertRaises(PermissionError): rehearse(**f)
