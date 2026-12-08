"""Versioned synthetic learning register; no operational authorization."""
import sqlite3
import json
import re
from datetime import datetime, timezone
from pathlib import Path

STAGES=("evidence","validated","decision","approved","action","outcome","lesson")
FIELDS={
 "evidence":("source_ref","observation"),
 "validated":("reason",),
 "decision":("hypothesis","metric","baseline","target","direction","population","measurement_plan"),
 "approved":("reason",),
 "action":("description","owner_ref"),
 "outcome":("actual","measurement_ref","limitations"),
 "lesson":("interpretation","next_step"),
}
SCHEMA="""
CREATE TABLE event(
 cycle TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq BETWEEN 0 AND 6),
 stage TEXT NOT NULL, actor TEXT NOT NULL, recorded_at TEXT NOT NULL,
 payload TEXT NOT NULL, previous INTEGER,
 PRIMARY KEY(cycle,seq),
 FOREIGN KEY(cycle,previous) REFERENCES event(cycle,seq),
 CHECK((seq=0 AND previous IS NULL) OR (seq>0 AND previous IS NOT NULL AND previous=seq-1)),
 CHECK(stage=CASE seq WHEN 0 THEN 'evidence' WHEN 1 THEN 'validated'
 WHEN 2 THEN 'decision' WHEN 3 THEN 'approved' WHEN 4 THEN 'action'
 WHEN 5 THEN 'outcome' WHEN 6 THEN 'lesson' END)
) STRICT;
CREATE TRIGGER event_no_update BEFORE UPDATE ON event BEGIN
 SELECT RAISE(ABORT,'append only'); END;
CREATE TRIGGER event_no_delete BEFORE DELETE ON event BEGIN
 SELECT RAISE(ABORT,'append only'); END;
PRAGMA user_version=1;
"""
def demo_ref(value):
    if not isinstance(value,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",value):
        raise ValueError("Synthetic reference required")

def initialize(db):
    if db.in_transaction:
        raise ValueError("Active transaction")
    db.execute("PRAGMA foreign_keys=ON")
    version=db.execute("PRAGMA user_version").fetchone()[0]
    objects={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    if version==0 and not objects:
        db.executescript("BEGIN IMMEDIATE;"+SCHEMA+"COMMIT;")
    elif version!=1 or objects!={"event","event_no_update","event_no_delete"}:
        raise ValueError("Unexpected schema")
    if db.execute("PRAGMA integrity_check").fetchone()!=("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Integrity failure")

def open_demo(path):
    path=Path(path)
    if path.name!="learning-demo.sqlite3" or path.is_symlink():
        raise ValueError("Dedicated demo filename required")
    db=sqlite3.connect(path)
    try:
        initialize(db)
        return db
    except Exception:
        db.close()
        raise

def append(db,cycle,stage,actor,payload):
    demo_ref(cycle)
    demo_ref(actor)
    if stage not in FIELDS or not isinstance(payload,dict) or set(payload)!=set(FIELDS[stage]):
        raise ValueError("Invalid event")
    for k,v in payload.items():
        if k in ("baseline","target","actual"):
            if type(v) not in (int,float) or not -1e12<=v<=1e12:
                raise ValueError("Invalid measurement")
        elif not isinstance(v,str) or not v.strip() or len(v)>4000:
            raise ValueError("Invalid text")
        if k.endswith("_ref"):
            demo_ref(v)
    if stage=="decision":
        if payload["direction"] not in ("increase","decrease"):
            raise ValueError("Invalid direction")
        if not (payload["target"]>payload["baseline"] if payload["direction"]=="increase" else payload["target"]<payload["baseline"]):
            raise ValueError("Target must improve baseline")
    if stage=="lesson" and payload["next_step"] not in ("adapt","repeat","stop","propose_scale"):
        raise ValueError("Invalid next step")
    if db.in_transaction or db.execute("PRAGMA foreign_keys").fetchone()!=(1,):
        raise ValueError("Unsafe connection")
    db.execute("BEGIN IMMEDIATE")
    try:
        seq=STAGES.index(stage)
        history=db.execute("SELECT seq,actor FROM event WHERE cycle=? ORDER BY seq",(cycle,)).fetchall()
        if len(history)!=seq:
            raise ValueError("Invalid transition")
        if stage in ("validated","approved") and actor==history[-1][1]:
            raise ValueError("Independent simulated reviewer required")
        db.execute("INSERT INTO event VALUES (?,?,?,?,?,?,?)",
          (cycle,seq,stage,actor,datetime.now(timezone.utc).isoformat(),json.dumps(payload,sort_keys=True,allow_nan=False),seq-1 if seq else None))
        db.commit()
    except Exception:
        db.rollback()
        raise

def trace(db,cycle):
    demo_ref(cycle)
    rows=[{"stage":s,"actor":a,"recorded_at":t,"payload":json.loads(p)}
          for s,a,t,p in db.execute("SELECT stage,actor,recorded_at,payload FROM event WHERE cycle=? ORDER BY seq",(cycle,))]
    result={"cycle":cycle,"synthetic":True,"events":rows,"target_met":None,"causal_impact":None,"execution_authorized":False}
    if len(rows)>=6:
        plan=rows[2]["payload"]
        actual=rows[5]["payload"]["actual"]
        result["target_met"]=actual>=plan["target"] if plan["direction"]=="increase" else actual<=plan["target"]
    return result
