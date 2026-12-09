"""Supplementary CBE rehearsal; never awards official credits."""
import json
from pipelines.analysis import career_center as c, skills_passport as passport

def initialize(db):
    c.guard(db)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE cbe_rubric(ref TEXT PRIMARY KEY, programme TEXT NOT NULL,
      sequence_id INTEGER NOT NULL REFERENCES curriculum_sequences(id),
      skill TEXT NOT NULL REFERENCES skills(code), level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 4),
      objective TEXT NOT NULL, criterion TEXT NOT NULL, author TEXT NOT NULL, reviewer TEXT NOT NULL);
    CREATE TABLE cbe_attempt(ref TEXT PRIMARY KEY, rubric TEXT NOT NULL REFERENCES cbe_rubric(ref),
      student TEXT NOT NULL, source TEXT NOT NULL, artifact TEXT NOT NULL, submitter TEXT NOT NULL,
      UNIQUE(rubric,student,artifact));
    CREATE TABLE cbe_review(attempt TEXT PRIMARY KEY REFERENCES cbe_attempt(ref),
      reviewer TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('validated','rejected')), reason TEXT NOT NULL);
    """)
    for table in ("cbe_rubric","cbe_attempt","cbe_review"):
        for op in ("UPDATE","DELETE"):
            db.execute(f"CREATE TRIGGER {table}_{op.lower()} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'Append only'); END")

def rubric(db,ref,programme,sequence,skill,level,objective,criterion,author,reviewer):
    c.guard(db)
    for v in (ref,author,reviewer): c.ref(v)
    if author==reviewer or type(level) is not int or not 1<=level<=4:
        raise ValueError("Independent review and valid level required")
    if any(not isinstance(v,str) or not v.strip() or len(v)>4000 for v in (objective,criterion)):
        raise ValueError("Explicit objective and criterion required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("""SELECT 1 FROM curriculum_sequences q JOIN curriculum_units u ON u.id=q.unit_id
          JOIN curriculum_skills m ON m.sequence_id=q.id JOIN skills s ON s.id=m.skill_id
          WHERE q.id=? AND u.programme_code=? AND s.code=? AND m.validation_status='validated'""",(sequence,programme,skill)).fetchone()
        if not row: raise ValueError("Validated curriculum alignment required")
        db.execute("INSERT INTO cbe_rubric VALUES (?,?,?,?,?,?,?,?,?)",(ref,programme,sequence,skill,level,objective,criterion,author,reviewer))

def submit(db,ref,rubric_ref,student,source,artifact,submitter):
    c.guard(db)
    for v in (ref,rubric_ref,student,artifact,submitter): c.ref(v)
    if source not in ("classroom","mission","internship"): raise ValueError("Invalid source")
    programme=db.execute("SELECT programme FROM cbe_rubric WHERE ref=?",(rubric_ref,)).fetchone()
    if not programme: raise ValueError("Unknown rubric")
    passport.profile(db,programme[0],student,[])
    with db:
        db.execute("INSERT INTO cbe_attempt VALUES (?,?,?,?,?,?)",(ref,rubric_ref,student,source,artifact,submitter))

def review(db,attempt,reviewer,decision,reason):
    c.guard(db)
    c.ref(attempt); c.ref(reviewer)
    if decision not in ("validated","rejected") or not isinstance(reason,str) or not reason.strip():
        raise ValueError("Decision and rationale required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT student,submitter FROM cbe_attempt WHERE ref=?",(attempt,)).fetchone()
        if not row or reviewer in row: raise PermissionError("Independent reviewer required")
        db.execute("INSERT INTO cbe_review VALUES (?,?,?,?)",(attempt,reviewer,decision,reason))

def profile(db,programme,student):
    c.guard(db)
    rows=db.execute("""SELECT r.skill,r.level,a.source,a.artifact,COALESCE(v.decision,'pending'),v.reviewer
      FROM cbe_attempt a JOIN cbe_rubric r ON r.ref=a.rubric LEFT JOIN cbe_review v ON v.attempt=a.ref
      JOIN curriculum_skills m ON m.sequence_id=r.sequence_id JOIN skills s ON s.id=m.skill_id AND s.code=r.skill
      WHERE r.programme=? AND a.student=? AND m.validation_status='validated' ORDER BY a.ref""",(programme,student))
    observations=[dict(zip(("skill","level","source","artifact_ref","status","review_ref"),row)) for row in rows]
    return passport.profile(db,programme,student,observations)

def analytics(db,programme,students):
    return passport.learning_summary([profile(db,programme,s) for s in students])
