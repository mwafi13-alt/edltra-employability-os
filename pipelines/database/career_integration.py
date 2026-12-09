"""Read-only legacy reconciliation; returns a disposable integrated candidate."""
import json
from pipelines.analysis import career_center as c
from pipelines.database.integration_rehearsal import build

def migrate(legacy,hr,programme,students,companies,enrollments):
    c.guard(legacy); c.guard(hr)
    db=build(programme,students,companies,enrollments,[],[])
    try:
        db.executescript("""
        CREATE TABLE company_review(id INTEGER PRIMARY KEY, company TEXT NOT NULL REFERENCES company(ref),
          decision TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL, reviewed_at TEXT NOT NULL);
        CREATE TABLE hr_feedback(id INTEGER PRIMARY KEY, company TEXT NOT NULL REFERENCES company(ref),
          programme TEXT NOT NULL REFERENCES programme(code), payload TEXT NOT NULL,status TEXT NOT NULL);
        CREATE TABLE hr_review(id INTEGER PRIMARY KEY, feedback_id INTEGER NOT NULL REFERENCES hr_feedback(id),
          decision TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL, reviewed_at TEXT NOT NULL);
        CREATE TABLE integrated_internship(id TEXT PRIMARY KEY, enrollment TEXT NOT NULL, programme TEXT NOT NULL,
          company TEXT NOT NULL REFERENCES company(ref), academic_year INTEGER NOT NULL CHECK(academic_year IN (1,2)),
          start_date TEXT NOT NULL,end_date TEXT NOT NULL, FOREIGN KEY(enrollment,programme) REFERENCES enrollment(ref,programme),
          UNIQUE(enrollment,academic_year));
        CREATE TABLE integrated_internship_event(internship_id TEXT REFERENCES integrated_internship(id),
          seq INTEGER,stage TEXT NOT NULL,actor TEXT NOT NULL,evidence TEXT NOT NULL,PRIMARY KEY(internship_id,seq));
        """)
        names={}
        ids={}
        with db:
            for ident,name,city,sector,key,status in legacy.execute("SELECT * FROM company"):
                c.ref(name); c.ref(city); c.ref(sector)
                row=db.execute("SELECT company FROM company_identity WHERE instance='DEMO-LEGACY' AND external_id=?",("DEMO-C"+str(ident),)).fetchone()
                if not row or name in names: raise ValueError("Explicit unambiguous company mapping required")
                ids[ident]=row[0]; names[name]=row[0]
            for ident,cid,decision,reviewer,reason,stamp in legacy.execute("SELECT * FROM review"):
                c.ref(reviewer); c.ref(reason)
                db.execute("INSERT INTO company_review VALUES (?,?,?,?,?,?)",(ident,ids[cid],decision,reviewer,reason,stamp))
            for ident,payload,status in hr.execute("SELECT * FROM feedback"):
                item=json.loads(payload)
                if item["programme"]!=programme: raise ValueError("Programme mismatch")
                for key in ("company_ref","subject_ref","statement","evidence_ref","permission_ref"): c.ref(item[key])
                db.execute("INSERT INTO hr_feedback VALUES (?,?,?,?,?)",(ident,names[item["company_ref"]],programme,payload,status))
            for ident,fid,decision,reviewer,reason,stamp in hr.execute("SELECT * FROM review"):
                c.ref(reviewer); c.ref(reason)
                db.execute("INSERT INTO hr_review VALUES (?,?,?,?,?,?)",(ident,fid,decision,reviewer,reason,stamp))
            for ident,student,company,p,year,start,end in legacy.execute("SELECT * FROM internship"):
                for value in (ident,student,company): c.ref(value)
                if p!=programme: raise ValueError("Programme mismatch")
                row=db.execute("SELECT ref FROM enrollment WHERE student=? AND programme=?",(student,p)).fetchone()
                if not row: raise ValueError("Missing enrollment")
                db.execute("INSERT INTO integrated_internship VALUES (?,?,?,?,?,?,?)",(ident,row[0],p,names[company],year,start,end))
            for ident,seq,stage,actor,evidence in legacy.execute("SELECT * FROM internship_event"):
                c.ref(actor); c.ref(evidence)
                db.execute("INSERT INTO integrated_internship_event VALUES (?,?,?,?,?)",(ident,seq,stage,actor,evidence))
        if db.execute("PRAGMA foreign_key_check").fetchone(): raise RuntimeError("Foreign key failure")
        return db
    except BaseException:
        db.close()
        raise
