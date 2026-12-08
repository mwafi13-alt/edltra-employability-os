import unittest,tempfile
from pathlib import Path
from pipelines.database.connection import connect,ROOT
from pipelines.database.market_migration import rehearse,validate_v2,readiness
from pipelines.database.validate import validate

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((ROOT/"config/schema.sql").read_text())
    def test_preserve(self):
        with self.db:
            self.db.execute("INSERT INTO skills(code,label,category) VALUES ('DEMO','Fixture','digital')")
        rehearse(self.db)
        validate_v2(self.db)
        self.assertEqual(self.db.execute("SELECT code FROM skills").fetchone(),("DEMO",))
    def test_repeat_denied(self):
        rehearse(self.db)
        with self.assertRaises(RuntimeError): rehearse(self.db)
    def test_restore(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.sqlite3"
            backup=connect(p)
            try:
                self.db.backup(backup)
                rehearse(self.db)
                validate(backup)
                self.db.backup(backup)
                validate_v2(backup)
            finally: backup.close()
            reopened=connect(p)
            try: validate_v2(reopened)
            finally: reopened.close()
    def test_persistent_denied(self):
        with tempfile.TemporaryDirectory() as d:
            db=connect(Path(d)/"fixture.sqlite3")
            try:
                self.db.backup(db)
                with self.assertRaises(PermissionError): rehearse(db)
                validate(db)
            finally: db.close()
    def test_gate(self):
        self.assertFalse(readiness()["market_data_authorized"])
        self.assertFalse(readiness()["personal_data_authorized"])
