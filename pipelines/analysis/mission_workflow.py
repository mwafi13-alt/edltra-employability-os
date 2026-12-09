"""Disposable simulation workflow; no live ERP or LMS writes."""
import json
from pipelines.analysis import career_center as c, virtual_enterprise as ve, cbe

def initialize(db):
    c.guard(db)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE ve_run(ref TEXT PRIMARY KEY, missions TEXT NOT NULL);
    CREATE TABLE ve_delivery(run TEXT REFERENCES ve_run(ref), step INTEGER, student TEXT NOT NULL,
      artifacts TEXT NOT NULL, PRIMARY KEY(run,step));
    """)

def start(db,ref,missions):
    c.guard(db); c.ref(ref)
    if not isinstance(missions,list) or len(missions)<2: raise ValueError("Multiple missions required")
    for m in missions: ve.validate_mission(db,m)
    if len({m["code"] for m in missions})!=len(missions) or len({(m["programme"],m["year"]) for m in missions})!=1:
        raise ValueError("Unique missions in one programme and year required")
    with db: db.execute("INSERT INTO ve_run VALUES (?,?)",(ref,json.dumps(missions,sort_keys=True)))

def deliver(db,run,code,student,artifacts):
    c.guard(db); c.ref(run); c.ref(student)
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT missions FROM ve_run WHERE ref=?",(run,)).fetchone()
        if not row: raise ValueError("Unknown run")
        missions=json.loads(row[0])
        n=db.execute("SELECT count(*) FROM ve_delivery WHERE run=?",(run,)).fetchone()[0]
        if n>=len(missions) or missions[n]["code"]!=code: raise ValueError("Previous mission required")
        if not isinstance(artifacts,dict) or set(artifacts)!=set(missions[n]["deliverables"]): raise ValueError("Complete deliverables required")
        for ref in artifacts.values(): c.ref(ref)
        db.execute("INSERT INTO ve_delivery VALUES (?,?,?,?)",(run,n,student,json.dumps(artifacts,sort_keys=True)))

def submit_assessment(db,run,code,skill,rubric,attempt,submitter):
    c.guard(db)
    row=db.execute("SELECT missions FROM ve_run WHERE ref=?",(run,)).fetchone()
    if not row: raise ValueError("Unknown run")
    missions=json.loads(row[0])
    for n,m in enumerate(missions):
        if m["code"]==code: break
    else: raise ValueError("Unknown mission")
    criteria=[r for r in m["rubric"] if r["skill"]==skill]
    if len(criteria)!=1: raise ValueError("Unknown mission criterion")
    criterion=criteria[0]
    r=db.execute("SELECT programme,skill,level,criterion FROM cbe_rubric WHERE ref=?",(rubric,)).fetchone()
    if r!=(m["programme"],skill,criterion["target_level"],criterion["criterion"]): raise ValueError("Rubric mismatch")
    delivery=db.execute("SELECT student,artifacts FROM ve_delivery WHERE run=? AND step=?",(run,n)).fetchone()
    if not delivery: raise ValueError("Missing deliverable")
    cbe.submit(db,attempt,rubric,delivery[0],"mission",json.loads(delivery[1])[criterion["deliverable"]],submitter)

def report(db,run):
    c.guard(db)
    row=db.execute("SELECT missions FROM ve_run WHERE ref=?",(run,)).fetchone()
    if not row: raise ValueError("Unknown run")
    n=db.execute("SELECT count(*) FROM ve_delivery WHERE run=?",(run,)).fetchone()[0]
    missions=json.loads(row[0])
    return {"synthetic":True,"delivered":n,"total":len(missions),"next":missions[n]["code"] if n<len(missions) else None,"operational_authorized":False}
