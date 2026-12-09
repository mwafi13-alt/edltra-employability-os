import tempfile,unittest
from pathlib import Path
from datetime import date
from pipelines.database.connection import connect
from pipelines.collection.operational_research import initialize,execute,copy_new,private
from pipelines.collection.source_qualification import registry

class OperationalResearchTest(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"research.sqlite3"
            memory=connect(":memory:")
            initialize(memory)
            db=connect(path)
            try:
                memory.backup(db)
            finally:
                memory.close()
                db.close()
            db=connect(path)
            try:
                self.assertEqual(execute(db,"status")["skills"],36)
                source=next(k for k,v in registry().items() if v["type"]=="jobs")
                today=date.today().isoformat()
                permission=dict(source_id=source,method="manual",decision="approved",reviewer="DEMO-R",permission_reference="DEMO-P",license="synthetic",scope="job_research",reviewed_on=today,expires_on=today)
                with self.assertRaises(PermissionError):
                    execute(db,"approve",permission)
                execute(db,"approve",permission,True)
                job=dict(source_id=source,url=registry()[source]["url"],title="DEMO-title",description="DEMO Excel obligatoire.",privacy_reviewed=True)
                jid=execute(db,"import",job,True)["job_id"]
                with self.assertRaises(ValueError):
                    execute(db,"import",job,True)
                execute(db,"review",dict(job_id=jid,decision="validated",reviewer="DEMO-R",reason="Synthetic review"),True)
                candidate=next(r for r in execute(db,"extract",dict(job_id=jid),True) if r["skill_code"]=="DIG-001")
                execute(db,"skill-review",dict(job_id=jid,skill_code="DIG-001",start=candidate["start"],end=candidate["end"],level="required",decision="validated",reviewer="DEMO-R",reason="Synthetic review"),True)
                curriculum=dict(programme="TS_GTL",official_source="DEMO curriculum",verified=True,expected_hours={"1":2,"2":3},units=[dict(year=y,code="U1",title="DEMO",sequences=[dict(code="S1",title="Excel",hours=y+1)]) for y in (1,2)])
                execute(db,"curriculum",curriculum,True)
                execute(db,"mapping",dict(programme="TS_GTL",year=1,unit_code="U1",sequence_code="S1",skill_code="DIG-001",evidence_text="Excel",decision="validated",reviewer="DEMO-R",reason="Synthetic mapping"),True)
                self.assertEqual(execute(db,"report")["market"]["selected_ads"],1)
                self.assertEqual(execute(db,"report")["gap"]["curriculum_sequences"],2)
                execute(db,"revoke",dict(source_id=source,reason="Synthetic revocation"))
                self.assertEqual(execute(db,"report")["market"]["selected_ads"],0)
                with self.assertRaises(PermissionError):
                    execute(db,"extract",dict(job_id=jid),True)
                backup=connect(Path(folder)/"backup.sqlite3")
                try: db.backup(backup)
                finally: backup.close()
            finally: db.close()
            backup=connect(Path(folder)/"backup.sqlite3")
            restored=connect(Path(folder)/"restored.sqlite3")
            try:
                backup.backup(restored)
                self.assertEqual(execute(restored,"status")["jobs"],1)
                self.assertEqual(execute(restored,"report")["market"]["selected_ads"],0)
                self.assertGreaterEqual(len(execute(restored,"audit")),7)
            finally:
                backup.close()
                restored.close()

    def test_negative_paths_and_recovery(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            db=connect(":memory:")
            try:
                initialize(db)
                for command in ("approve","import","review","extract","skill-review","curriculum","mapping"):
                    with self.assertRaises(PermissionError):
                        execute(db,command,{},False)
                    with self.assertRaises(PermissionError):
                        execute(db,command,{},1)
                with self.assertRaises(ValueError):
                    execute(db,"status",[])
                db.execute("BEGIN")
                with self.assertRaises(RuntimeError):
                    execute(db,"status")
                db.rollback()
                target=root/"backup.sqlite3"
                copy_new(db,target)
                private(target)
                before=target.read_bytes()
                with self.assertRaises(FileExistsError):
                    copy_new(db,target)
                self.assertEqual(target.read_bytes(),before)
                link=root/"link.sqlite3"
                link.symlink_to(target)
                with self.assertRaises(PermissionError):
                    private(link)
                os.chmod(target,0o644)
                with self.assertRaises(PermissionError):
                    private(target)
                os.chmod(target,0o600)
                backup=connect(target)
                try:
                    restored=root/"restored.sqlite3"
                    copy_new(backup,restored)
                    recovered=connect(restored)
                    try:
                        self.assertEqual(execute(recovered,"status")["skills"],36)
                    finally:
                        recovered.close()
                finally:
                    backup.close()
            finally:
                db.close()
