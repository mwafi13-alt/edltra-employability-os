"""Synthetic integration contract; never opens an existing operational database."""
import sqlite3
import tempfile
from pathlib import Path
from pipelines.analysis.programme_registry import require_programme
from pipelines.analysis.career_center import ref

SCHEMA = """
CREATE TABLE programme(code TEXT PRIMARY KEY) STRICT;
CREATE TABLE cohort(ref TEXT PRIMARY KEY, programme TEXT NOT NULL REFERENCES programme(code),
 UNIQUE(ref,programme)) STRICT;
CREATE TABLE student(ref TEXT PRIMARY KEY) STRICT;
CREATE TABLE company(ref TEXT PRIMARY KEY) STRICT;
CREATE TABLE enrollment(ref TEXT PRIMARY KEY, student TEXT NOT NULL REFERENCES student(ref),
 cohort TEXT NOT NULL, programme TEXT NOT NULL,
 FOREIGN KEY(cohort,programme) REFERENCES cohort(ref,programme),
 UNIQUE(student,cohort), UNIQUE(ref,programme)) STRICT;
CREATE TABLE student_identity(instance TEXT NOT NULL, external_id TEXT NOT NULL,
 student TEXT NOT NULL REFERENCES student(ref), PRIMARY KEY(instance,external_id)) STRICT;
CREATE TABLE company_identity(instance TEXT NOT NULL, external_id TEXT NOT NULL,
 company TEXT NOT NULL REFERENCES company(ref), PRIMARY KEY(instance,external_id)) STRICT;
CREATE TABLE evidence(ref TEXT PRIMARY KEY, enrollment TEXT NOT NULL, programme TEXT NOT NULL,
 artifact TEXT NOT NULL, submitter TEXT NOT NULL,
 FOREIGN KEY(enrollment,programme) REFERENCES enrollment(ref,programme),
 UNIQUE(ref,submitter)) STRICT;
CREATE TABLE evidence_review(evidence TEXT PRIMARY KEY, submitter TEXT NOT NULL,
 reviewer TEXT NOT NULL CHECK(reviewer<>submitter),
 decision TEXT NOT NULL CHECK(decision IN ('validated','rejected')),
 FOREIGN KEY(evidence,submitter) REFERENCES evidence(ref,submitter)) STRICT;
PRAGMA user_version=1;
"""

def build(programme, students, companies, enrollments, evidence, reviews):
    require_programme(programme)
    db=sqlite3.connect(":memory:")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        with db:
            db.execute("INSERT INTO programme VALUES (?)",(programme,))
            db.execute("INSERT INTO cohort VALUES ('DEMO-COHORT',?)",(programme,))
            for table, rows in (("student",students),("company",companies)):
                for internal,instance,external in rows:
                    for value in (internal,instance,external): ref(value)
                    db.execute(f"INSERT OR IGNORE INTO {table} VALUES (?)",(internal,))
                    db.execute(f"INSERT INTO {table}_identity VALUES (?,?,?)",(instance,external,internal))
            for enrollment,student in enrollments:
                ref(enrollment); ref(student)
                db.execute("INSERT INTO enrollment VALUES (?,?,'DEMO-COHORT',?)",(enrollment,student,programme))
            for e,enrollment,artifact,author in evidence:
                for value in (e,enrollment,artifact,author): ref(value)
                db.execute("INSERT INTO evidence VALUES (?,?,?,?,?)",(e,enrollment,programme,artifact,author))
            for e,author,reviewer,decision in reviews:
                for value in (e,author,reviewer): ref(value)
                db.execute("INSERT INTO evidence_review VALUES (?,?,?,?)",(e,author,reviewer,decision))
        return db
    except BaseException:
        db.close()
        raise

def snapshot(db):
    if db.execute("PRAGMA foreign_key_check").fetchone() or db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise RuntimeError("Integrity failure")
    return {t:db.execute(f"SELECT * FROM {t} ORDER BY 1,2" if t not in ("programme","student","company") else f"SELECT * FROM {t} ORDER BY 1").fetchall()
            for t in ("programme","cohort","student","company","enrollment","student_identity","company_identity","evidence","evidence_review")}

def rehearse(programme,students,companies,enrollments,evidence,reviews):
    db=build(programme,students,companies,enrollments,evidence,reviews)
    try:
        before=snapshot(db)
        with tempfile.TemporaryDirectory(prefix="edltra-integration-") as folder:
            path=Path(folder)/"candidate.sqlite3"
            with path.open("xb"): pass
            path.chmod(0o600)
            target=sqlite3.connect(path)
            try: db.backup(target)
            finally: target.close()
            reopened=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
            try:
                reopened.execute("PRAGMA foreign_keys=ON")
                if snapshot(reopened)!=before or reopened.execute("PRAGMA user_version").fetchone()!=(1,):
                    raise RuntimeError("Persistence reconciliation failed")
            finally: reopened.close()
        return {"synthetic":True,"counts":{k:len(v) for k,v in before.items()},
                "reopened_equal":True,"operational_authorized":False}
    finally: db.close()
