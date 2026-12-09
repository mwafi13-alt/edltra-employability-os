"""Advisory workflow rehearsal; no real company or personal data authorization."""
import json
import re
from pipelines.collection import company_intelligence as companies
from pipelines.analysis import hr_validation as hr
from pipelines.analysis.programme_registry import require_programme

STAGES=("recommendation","decision","action","outcome","lesson")

def initialize(db):
    if db.in_transaction or any(r[2] for r in db.execute("PRAGMA database_list")):
        raise PermissionError("Disposable memory only")
    companies.initialize(db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS advisory_event(
      cycle TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq BETWEEN 0 AND 4),
      stage TEXT NOT NULL, payload TEXT NOT NULL, actor TEXT NOT NULL,
      recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY(cycle,seq));
    CREATE TABLE IF NOT EXISTS advisory_meeting(
      ref TEXT PRIMARY KEY, programme TEXT NOT NULL, agenda TEXT NOT NULL,
      minutes_ref TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS advisory_evidence(
      cycle TEXT PRIMARY KEY, snapshot TEXT NOT NULL);
    CREATE TRIGGER IF NOT EXISTS advisory_evidence_no_update BEFORE UPDATE ON advisory_evidence
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    CREATE TRIGGER IF NOT EXISTS advisory_evidence_no_delete BEFORE DELETE ON advisory_evidence
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    CREATE TRIGGER IF NOT EXISTS advisory_no_update BEFORE UPDATE ON advisory_event
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    CREATE TRIGGER IF NOT EXISTS advisory_no_delete BEFORE DELETE ON advisory_event
    BEGIN SELECT RAISE(ABORT,'Append only'); END;
    """)

def demo(value):
    value=hr.nonblank(value)
    if not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,100}",value):
        raise PermissionError("Synthetic reference required")
    return value

def meeting(db,ref,programme,agenda,minutes_ref):
    if db.in_transaction or any(r[2] for r in db.execute("PRAGMA database_list")):
        raise PermissionError("Disposable memory only")
    require_programme(programme)
    with db:
        db.execute("INSERT INTO advisory_meeting VALUES (?,?,?,?)",(demo(ref),programme,hr.nonblank(agenda),demo(minutes_ref)))

def append(db,feedback_db,cycle,stage,actor,data):
    if db.in_transaction or feedback_db.in_transaction or any(r[2] for conn in (db,feedback_db) for r in conn.execute("PRAGMA database_list")):
        raise PermissionError("Disposable independent memory stores required")
    cycle,actor=demo(cycle),demo(actor)
    fields={
      "recommendation":{"company_id","feedback_id","programme","meeting_ref","proposal"},
      "decision":{"decision","reason"},
      "action":{"owner","description","metric","target"},
      "outcome":{"actual","evidence_ref","limitations"},
      "lesson":{"interpretation","next_step"}}
    if stage not in fields or not isinstance(data,dict) or set(data)!=fields[stage]:
        raise ValueError("Invalid stage payload")
    for k,v in data.items():
        if k not in ("company_id","feedback_id","target","actual"):
            hr.nonblank(v)
        elif type(v) is not int or v<0:
            raise ValueError("Nonnegative integer required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        history=db.execute("SELECT stage,payload,actor FROM advisory_event WHERE cycle=? ORDER BY seq",(cycle,)).fetchall()
        n=len(history)
        if n>=len(STAGES) or STAGES[n]!=stage:
            raise ValueError("Stage order required")
        if stage=="recommendation":
            require_programme(data["programme"])
            demo(data["meeting_ref"])
            if not db.execute("SELECT 1 FROM advisory_meeting WHERE ref=? AND programme=?",(data["meeting_ref"],data["programme"])).fetchone():
                raise ValueError("Recorded meeting required")
            row=db.execute("SELECT name,status FROM company WHERE id=?",(data["company_id"],)).fetchone()
            feedback=feedback_db.execute("SELECT payload,status FROM feedback WHERE id=?",(data["feedback_id"],)).fetchone()
            if not row or row[1]!="validated" or not feedback or feedback[1]!="validated":
                raise ValueError("Validated company and feedback required")
            demo(row[0])
            record=json.loads(feedback[0])
            if record["company_ref"]!=row[0] or record["programme"]!=data["programme"]:
                raise ValueError("Company/programme mismatch")
            demo(record["evidence_ref"])
            demo(record["permission_ref"])
            db.execute("INSERT INTO advisory_evidence VALUES (?,?)",(cycle,json.dumps(record,sort_keys=True)))
        if stage in ("decision","action"):
            rec=json.loads(history[0][1])
            company=db.execute("SELECT status FROM company WHERE id=?",(rec["company_id"],)).fetchone()
            feedback=feedback_db.execute("SELECT payload,status FROM feedback WHERE id=?",(rec["feedback_id"],)).fetchone()
            snapshot=db.execute("SELECT snapshot FROM advisory_evidence WHERE cycle=?",(cycle,)).fetchone()
            if company!=("validated",) or not feedback or feedback[1]!="validated" or not snapshot or json.loads(snapshot[0])!=json.loads(feedback[0]):
                raise PermissionError("Evidence no longer validated")
        if stage=="decision":
            if actor==history[0][2] or data["decision"] not in ("approved","rejected"):
                raise ValueError("Separate decision actor required")
        if stage=="action":
            if json.loads(history[1][1])["decision"]!="approved":
                raise PermissionError("Rejected recommendation")
            demo(data["owner"])
        if stage=="outcome":
            demo(data["evidence_ref"])
        db.execute("INSERT INTO advisory_event(cycle,seq,stage,payload,actor) VALUES (?,?,?,?,?)",(cycle,n,stage,json.dumps(data,sort_keys=True),actor))

def report(db,cycle):
    rows=db.execute("SELECT stage,payload FROM advisory_event WHERE cycle=? ORDER BY seq",(demo(cycle),)).fetchall()
    stages={stage:json.loads(payload) for stage,payload in rows}
    achieved=None
    if "outcome" in stages:
        achieved=stages["outcome"]["actual"]>=stages["action"]["target"]
    return {"synthetic":True,"stages":stages,"target_achieved":achieved,"causal_effect":None,"confirmed_partnerships":None,"operational_authorized":False}
