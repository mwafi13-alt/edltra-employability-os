"""Synthetic integrated reporting; no operational access."""
import json
from pipelines.analysis import career_center as c, skills_passport as p, graduate_outcomes as g, virtual_enterprise as ve
from pipelines.database.pedagogical_integration import integrate

def profile(db,programme,student):
    c.guard(db)
    if not db.execute("SELECT 1 FROM enrollment WHERE student=? AND programme=?",(student,programme)).fetchone():
        raise ValueError("Missing enrollment")
    rows=db.execute("""SELECT r.skill,r.level,a.source,e.artifact,COALESCE(v.decision,'pending'),v.reviewer
      FROM pedagogical_attempt a JOIN evidence e ON e.ref=a.ref JOIN enrollment n ON n.ref=e.enrollment
      JOIN pedagogical_rubric r ON r.ref=a.rubric LEFT JOIN evidence_review v ON v.evidence=e.ref
      JOIN pedagogical_skill s ON s.code=r.skill JOIN pedagogical_mapping m ON m.skill=s.id AND m.sequence=r.sequence
      WHERE n.student=? AND n.programme=? AND r.programme=? AND m.status='validated' ORDER BY a.ref""",(student,programme,programme))
    observations=[dict(zip(("skill","level","source","artifact_ref","status","review_ref"),row)) for row in rows]
    import sqlite3
    catalogue=sqlite3.connect(":memory:")
    try:
        catalogue.execute("CREATE TABLE skills(code TEXT,label TEXT)")
        catalogue.executemany("INSERT INTO skills VALUES (?,?)",db.execute("SELECT code,label FROM pedagogical_skill"))
        return p.profile(catalogue,programme,student,observations)
    finally: catalogue.close()

def outcomes(db,programme):
    c.guard(db)
    members=[r[0] for r in db.execute("SELECT student FROM enrollment WHERE programme=? ORDER BY student",(programme,))]
    rows=[json.loads(r[0]) for r in db.execute("SELECT payload FROM integrated_outcome ORDER BY student,month")]
    return g.report(programme,"DEMO-COHORT",members,rows)

def migrate(legacy,hr,skills,programme,students,companies,enrollments,observations):
    db=integrate(legacy,hr,skills,programme,students,companies,enrollments)
    try:
        db.executescript("""
        CREATE TABLE integrated_run(ref TEXT PRIMARY KEY, missions TEXT NOT NULL);
        CREATE TABLE integrated_delivery(run TEXT REFERENCES integrated_run(ref),step INTEGER,enrollment TEXT NOT NULL REFERENCES enrollment(ref),artifacts TEXT NOT NULL,PRIMARY KEY(run,step));
        CREATE TABLE integrated_outcome(student TEXT REFERENCES student(ref),month INTEGER,payload TEXT NOT NULL,PRIMARY KEY(student,month));
        """)
        members=[r[0] for r in db.execute("SELECT student FROM enrollment WHERE programme=? ORDER BY student",(programme,))]
        expected=g.report(programme,"DEMO-COHORT",members,observations)
        with db:
            for row in observations:
                db.execute("INSERT INTO integrated_outcome VALUES (?,?,?)",(row["subject"],row["month"],json.dumps(row,sort_keys=True)))
            tables={r[0] for r in skills.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if ("ve_run" in tables)!=("ve_delivery" in tables): raise ValueError("Incomplete mission schema")
            if "ve_run" in tables:
                for ref,raw in skills.execute("SELECT * FROM ve_run"):
                    c.ref(ref)
                    missions=json.loads(raw)
                    for m in missions:
                        ve.validate_mission(skills,m)
                        if m["programme"]!=programme: raise ValueError("Programme mismatch")
                    db.execute("INSERT INTO integrated_run VALUES (?,?)",(ref,raw))
                    for step,student,artifacts in skills.execute("SELECT step,student,artifacts FROM ve_delivery WHERE run=? ORDER BY step",(ref,)):
                        n=db.execute("SELECT count(*) FROM integrated_delivery WHERE run=?",(ref,)).fetchone()[0]
                        if step!=n or step>=len(missions): raise ValueError("Invalid mission sequence")
                        en=db.execute("SELECT ref FROM enrollment WHERE student=? AND programme=?",(student,programme)).fetchone()
                        if not en: raise ValueError("Missing enrollment")
                        a=json.loads(artifacts)
                        if set(a)!=set(missions[step]["deliverables"]): raise ValueError("Incomplete deliverables")
                        for v in a.values(): c.ref(v)
                        db.execute("INSERT INTO integrated_delivery VALUES (?,?,?,?)",(ref,step,en[0],artifacts))
        if db.execute("PRAGMA foreign_key_check").fetchone(): raise RuntimeError("Foreign key failure")
        if outcomes(db,programme)!=expected: raise RuntimeError("Outcome reconciliation failure")
        from pipelines.analysis import cbe
        for student in members:
            if profile(db,programme,student)!=cbe.profile(skills,programme,student): raise RuntimeError("Profile reconciliation failure")
        return db
    except BaseException:
        db.close()
        raise
