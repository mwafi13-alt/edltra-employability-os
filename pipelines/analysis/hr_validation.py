"""Local employer feedback register; no external portal or personal records."""
import sqlite3,json
from datetime import datetime,timezone
from pathlib import Path
from pipelines.analysis.programme_registry import require_programme
KINDS={"competency","mission","profile","internship","continuing_education"}
SCHEMA="""
CREATE TABLE IF NOT EXISTS feedback(
 id INTEGER PRIMARY KEY, payload TEXT NOT NULL UNIQUE,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','validated','rejected'))
);
CREATE TABLE IF NOT EXISTS review(
 id INTEGER PRIMARY KEY, feedback_id INTEGER NOT NULL REFERENCES feedback(id),
 decision TEXT NOT NULL CHECK(decision IN ('validated','rejected')),
 reviewer_role TEXT NOT NULL, reason TEXT NOT NULL, reviewed_at TEXT NOT NULL
);
"""
def initialize(db):
    if db.in_transaction:
        raise ValueError("Active transaction")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)

def open_local():
    root=Path(__file__).resolve().parents[2]
    path=root/"data/database/hr_validation.sqlite3"
    if path.resolve()!=path or not path.parent.is_dir():
        raise ValueError("Unsafe or missing local directory")
    db=sqlite3.connect(path)
    try:
        initialize(db)
        return db
    except Exception:
        db.close()
        raise

def nonblank(value):
    if not isinstance(value,str) or not value.strip() or len(value)>4000:
        raise ValueError("Invalid text")
    return value.strip()

def submit(db,record):
    keys={"company_ref","programme","kind","subject_ref","statement","evidence_ref","permission_ref"}
    if not isinstance(record,dict) or set(record)!=keys:
        raise ValueError("Invalid record")
    clean={k:nonblank(v) for k,v in record.items()}
    require_programme(clean["programme"])
    if clean["kind"] not in KINDS:
        raise ValueError("Unknown feedback kind")
    payload=json.dumps(clean,sort_keys=True,ensure_ascii=False)
    with db:
        db.execute("INSERT INTO feedback(payload) VALUES (?) ON CONFLICT(payload) DO NOTHING",(payload,))
        return db.execute("SELECT id FROM feedback WHERE payload=?",(payload,)).fetchone()[0]

def review(db,feedback_id,decision,reviewer_role,reason):
    if decision not in ("validated","rejected") or type(feedback_id) is not int:
        raise ValueError("Invalid decision")
    role=nonblank(reviewer_role)
    reason=nonblank(reason)
    with db:
        cursor=db.execute("UPDATE feedback SET status=? WHERE id=? AND status='pending'",(decision,feedback_id))
        if cursor.rowcount!=1:
            raise ValueError("Missing or already reviewed feedback")
        db.execute("INSERT INTO review(feedback_id,decision,reviewer_role,reason,reviewed_at) VALUES (?,?,?,?,?)",
                   (feedback_id,decision,role,reason,datetime.now(timezone.utc).isoformat()))

def dashboard(db,programme="TS_GTL"):
    require_programme(programme)
    counts={k:0 for k in ("pending","validated","rejected")}
    kinds={k:0 for k in sorted(KINDS)}
    for payload,status in db.execute("SELECT payload,status FROM feedback ORDER BY id"):
        r=json.loads(payload)
        if r["programme"]!=programme:
            continue
        counts[status]+=1
        if status=="validated":
            kinds[r["kind"]]+=1
    return {"programme":programme,"counts":counts,"validated_by_kind":kinds,
            "confirmed_market_demand":None,"confirmed_internships":None}

def decision_proposal(db,feedback_id):
    row=db.execute("SELECT payload,status FROM feedback WHERE id=?",(feedback_id,)).fetchone()
    if not row or row[1]!="validated":
        raise ValueError("Validated feedback required")
    r=json.loads(row[0])
    return {"feedback_id":feedback_id,"programme":r["programme"],"kind":r["kind"],
            "evidence_ref":r["evidence_ref"],"action":"review_with_pedagogical_team",
            "decision_status":"not_decided","outcome":None,"lesson":None}
