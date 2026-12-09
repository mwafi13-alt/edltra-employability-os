"""Synthetic internship coordination; ERP integration and real records gated."""
import re
from datetime import date
from pipelines.analysis.programme_registry import require_programme

def ref(value):
    if not isinstance(value,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",value):
        raise PermissionError("Synthetic reference required")
    return value

def guard(db):
    if db.in_transaction or any(r[2] for r in db.execute("PRAGMA database_list")):
        raise PermissionError("Independent disposable database required")

def initialize(db):
    guard(db)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE internship(
      id TEXT PRIMARY KEY, student TEXT NOT NULL, company TEXT NOT NULL,
      programme TEXT NOT NULL, academic_year INTEGER NOT NULL CHECK(academic_year IN (1,2)),
      start_date TEXT NOT NULL, end_date TEXT NOT NULL,
      UNIQUE(student,programme,academic_year));
    CREATE TABLE internship_event(
      internship_id TEXT NOT NULL REFERENCES internship(id), seq INTEGER NOT NULL,
      stage TEXT NOT NULL, actor TEXT NOT NULL, evidence TEXT NOT NULL,
      PRIMARY KEY(internship_id,seq));
    CREATE TRIGGER internship_event_no_update BEFORE UPDATE ON internship_event
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    CREATE TRIGGER internship_event_no_delete BEFORE DELETE ON internship_event
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    """)

def plan(db,identifier,student,company,programme,year,start,end):
    guard(db)
    require_programme(programme)
    for value in (identifier,student,company):
        ref(value)
    if type(year) is not int or year not in (1,2):
        raise ValueError("Academic year required")
    if date.fromisoformat(end)<=date.fromisoformat(start):
        raise ValueError("Invalid dates")
    with db:
        db.execute("INSERT INTO internship VALUES (?,?,?,?,?,?,?)",(identifier,student,company,programme,year,start,end))

STAGES=("agreement","started","completed","evaluated")
def advance(db,identifier,stage,actor,evidence):
    guard(db)
    for value in (identifier,actor,evidence):
        ref(value)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM internship WHERE id=?",(identifier,)).fetchone():
            raise ValueError("Unknown internship")
        rows=db.execute("SELECT stage,actor FROM internship_event WHERE internship_id=? ORDER BY seq",(identifier,)).fetchall()
        n=len(rows)
        if n>=len(STAGES) or stage!=STAGES[n]:
            raise ValueError("Invalid transition")
        if stage=="evaluated" and actor==rows[-1][1]:
            raise ValueError("Separate evaluator reference required")
        db.execute("INSERT INTO internship_event VALUES (?,?,?,?,?)",(identifier,n,stage,actor,evidence))

def report(db,programme):
    require_programme(programme)
    rows=db.execute("SELECT academic_year,COALESCE((SELECT stage FROM internship_event e WHERE e.internship_id=i.id ORDER BY seq DESC LIMIT 1),'planned'),count(*) FROM internship i WHERE programme=? GROUP BY academic_year,2",(programme,)).fetchall()
    return {"programme":programme,"synthetic":True,"counts":[dict(year=y,stage=s,count=n) for y,s,n in rows],"confirmed_placements":None,"employment_rate":None,"operational_authorized":False}
