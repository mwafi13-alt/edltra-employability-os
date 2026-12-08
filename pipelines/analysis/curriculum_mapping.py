"""Explicit curriculum mappings and human review, local research only."""
import argparse
import json
from pathlib import Path
from pipelines.database.connection import ROOT, connect
from pipelines.database.validate import validate
from pipelines.analysis.programme_registry import require_programme

def required(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Nonempty text required")
    return value.strip()

def propose(db, rows, programme="TS_GTL"):
    require_programme(programme)
    if not isinstance(rows,list) or not rows:
        raise ValueError("Expected nonempty mapping array")
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    inserted = existing = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for row in rows:
            year = row["year"]
            if type(year) is not int or year not in (1,2):
                raise ValueError("Invalid year")
            unit,seq,skill,evidence = (required(row[k]) for k in ("unit_code","sequence_code","skill_code","evidence_text"))
            target = db.execute("""SELECT s.id,s.title,k.id FROM curriculum_sequences s
                JOIN curriculum_units u ON u.id=s.unit_id CROSS JOIN skills k
                WHERE u.programme_code=? AND u.academic_year=? AND u.unit_code=?
                AND s.sequence_code=? AND k.code=?""",(programme,year,unit,seq,skill)).fetchone()
            if target is None:
                raise ValueError("Unknown sequence or competency")
            sid,title,kid = target
            if evidence not in title:
                raise ValueError("Evidence must be an exact excerpt of sequence title")
            old = db.execute("SELECT evidence_text FROM curriculum_skills WHERE sequence_id=? AND skill_id=?",(sid,kid)).fetchone()
            if old:
                if old[0] != evidence:
                    raise ValueError("Mapping conflict")
                existing += 1
            else:
                db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text) VALUES (?,?,?)",(sid,kid,evidence))
                inserted += 1
    return {"inserted":inserted,"existing":existing}

def review(db, sequence_id, skill_id, decision, reviewer, reason):
    reviewer,reason = required(reviewer),required(reason)
    if decision not in ("pending","validated","rejected"):
        raise ValueError("Invalid decision")
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("UPDATE curriculum_skills SET validation_status=? WHERE sequence_id=? AND skill_id=?",(decision,sequence_id,skill_id)).rowcount != 1:
            raise ValueError("Unknown mapping")
        db.execute("INSERT INTO validation_log(entity_type,entity_key,decision,reviewer_ref,reason) VALUES ('curriculum_skills',?,?,?,?)",(f"{sequence_id}:{skill_id}",decision,reviewer,reason))

def summary(db, programme="TS_GTL"):
    require_programme(programme)
    sequences = db.execute("SELECT count(*) FROM curriculum_sequences s JOIN curriculum_units u ON u.id=s.unit_id WHERE u.programme_code='TS_GTL'").fetchone()[0]
    statuses = dict(db.execute("""SELECT m.validation_status,count(*) FROM curriculum_skills m JOIN curriculum_sequences s ON s.id=m.sequence_id JOIN curriculum_units u ON u.id=s.unit_id WHERE u.programme_code='TS_GTL' GROUP BY m.validation_status""",(programme,)))
    return {"sequences":sequences,"mapping_statuses":statuses,"status":"awaiting_curriculum" if not sequences else "review_required","employer_demand_inferred":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--programme",default="TS_GTL")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("summary")
    a=sub.add_parser("propose"); a.add_argument("file",type=Path)
    r=sub.add_parser("review"); r.add_argument("sequence_id",type=int); r.add_argument("skill_id",type=int); r.add_argument("decision",choices=["pending","validated","rejected"]); r.add_argument("reviewer"); r.add_argument("reason")
    args=p.parse_args()
    db=connect()
    try:
        validate(db)
        if args.command=="summary":
            db.execute("PRAGMA query_only=ON")
            result=summary(db,args.programme)
        elif args.command=="propose":
            folder=ROOT/"data/curriculum"
            path=args.file.resolve()
            if folder.resolve()!=folder or not path.is_relative_to(folder):
                raise ValueError("Use local curriculum directory")
            result=propose(db,json.loads(path.read_text(encoding="utf-8")),args.programme)
        else:
            review(db,args.sequence_id,args.skill_id,args.decision,args.reviewer,args.reason)
            result=summary(db)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
