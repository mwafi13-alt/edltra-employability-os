"""Synthetic CBE migration into canonical career candidate."""
from pipelines.analysis import career_center as c, cbe
from pipelines.database.career_integration import migrate

def integrate(legacy,hr,skills,programme,students,companies,enrollments):
    c.guard(skills)
    db=migrate(legacy,hr,programme,students,companies,enrollments)
    try:
        db.executescript("""
        CREATE TABLE pedagogical_skill(id INTEGER PRIMARY KEY, code TEXT UNIQUE, label TEXT, category TEXT);
        CREATE TABLE pedagogical_unit(id INTEGER PRIMARY KEY, programme TEXT REFERENCES programme(code), year INTEGER, code TEXT,title TEXT,source TEXT);
        CREATE TABLE pedagogical_sequence(id INTEGER PRIMARY KEY, unit INTEGER REFERENCES pedagogical_unit(id),code TEXT,title TEXT,hours INTEGER);
        CREATE TABLE pedagogical_mapping(sequence INTEGER REFERENCES pedagogical_sequence(id),skill INTEGER REFERENCES pedagogical_skill(id),evidence TEXT,status TEXT,PRIMARY KEY(sequence,skill));
        CREATE TABLE pedagogical_rubric(ref TEXT PRIMARY KEY,programme TEXT REFERENCES programme(code),sequence INTEGER REFERENCES pedagogical_sequence(id),skill TEXT REFERENCES pedagogical_skill(code),level INTEGER CHECK(level BETWEEN 1 AND 4),objective TEXT,criterion TEXT,author TEXT,reviewer TEXT CHECK(author<>reviewer));
        CREATE TABLE pedagogical_attempt(ref TEXT PRIMARY KEY REFERENCES evidence(ref),rubric TEXT REFERENCES pedagogical_rubric(ref),source TEXT CHECK(source IN ('classroom','mission','internship')));
        CREATE TABLE pedagogical_review(ref TEXT PRIMARY KEY REFERENCES evidence_review(evidence),reason TEXT NOT NULL);
        """)
        with db:
            for src,dst in (("skills","pedagogical_skill"),("curriculum_units","pedagogical_unit"),("curriculum_sequences","pedagogical_sequence"),("curriculum_skills","pedagogical_mapping"),("cbe_rubric","pedagogical_rubric")):
                for row in skills.execute("SELECT * FROM "+src):
                    if src in ("curriculum_units","cbe_rubric") and row[1]!=programme: raise ValueError("Programme mismatch")
                    if src=="cbe_rubric":
                        for v in (row[0],row[7],row[8]): c.ref(v)
                    db.execute("INSERT INTO "+dst+" VALUES ("+",".join("?" for _ in row)+")",row)
            for attempt,rubric,student,source,artifact,author in skills.execute("SELECT * FROM cbe_attempt"):
                for v in (attempt,rubric,student,artifact,author): c.ref(v)
                en=db.execute("SELECT ref FROM enrollment WHERE student=? AND programme=?",(student,programme)).fetchone()
                if not en: raise ValueError("Missing enrollment")
                db.execute("INSERT INTO evidence VALUES (?,?,?,?,?)",(attempt,en[0],programme,artifact,author))
                db.execute("INSERT INTO pedagogical_attempt VALUES (?,?,?)",(attempt,rubric,source))
            for attempt,reviewer,decision,reason in skills.execute("SELECT * FROM cbe_review"):
                c.ref(reviewer)
                student,author=skills.execute("SELECT student,submitter FROM cbe_attempt WHERE ref=?",(attempt,)).fetchone()
                if reviewer in (student,author): raise PermissionError("Independent review required")
                db.execute("INSERT INTO evidence_review VALUES (?,?,?,?)",(attempt,author,reviewer,decision))
                db.execute("INSERT INTO pedagogical_review VALUES (?,?)",(attempt,reason))
        if db.execute("PRAGMA foreign_key_check").fetchone(): raise RuntimeError("Foreign key failure")
        return db
    except BaseException:
        db.close()
        raise
