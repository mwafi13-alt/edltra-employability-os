"""Synthetic opportunity coordination using existing company, HR and matching modules."""
import json
from pipelines.analysis import career_center as career, career_matching as matching
from pipelines.analysis.programme_registry import require_programme

def initialize(db):
    career.guard(db)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE career_offer(
      ref TEXT PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES company(id),
      feedback_id INTEGER NOT NULL, programme TEXT NOT NULL,
      kind TEXT NOT NULL CHECK(kind IN ('internship','employment')),
      capacity INTEGER NOT NULL CHECK(capacity>0), evidence TEXT NOT NULL);
    CREATE TABLE career_reservation(
      offer_ref TEXT NOT NULL REFERENCES career_offer(ref),
      student_ref TEXT NOT NULL, reviewer TEXT NOT NULL,
      PRIMARY KEY(offer_ref,student_ref));
    """)

def evidence(db,hr,company_id,feedback_id,programme,kind):
    career.guard(hr)
    company=db.execute("SELECT name,status FROM company WHERE id=?",(company_id,)).fetchone()
    row=hr.execute("SELECT payload,status FROM feedback WHERE id=?",(feedback_id,)).fetchone()
    if not company or company[1]!="validated" or not row or row[1]!="validated":
        raise PermissionError("Validated employer evidence required")
    career.ref(company[0])
    record=json.loads(row[0])
    expected="internship" if kind=="internship" else "profile"
    if (record["company_ref"],record["programme"],record["kind"])!=(company[0],programme,expected):
        raise ValueError("Evidence scope mismatch")
    career.ref(record["evidence_ref"])
    career.ref(record["permission_ref"])
    return json.dumps(record,sort_keys=True)

def register(db,hr,ref,company_id,feedback_id,programme,kind,capacity):
    career.guard(db)
    career.ref(ref)
    require_programme(programme)
    if kind not in ("internship","employment") or type(capacity) is not int or capacity<1:
        raise ValueError("Invalid offer")
    with db:
        db.execute("BEGIN IMMEDIATE")
        snapshot=evidence(db,hr,company_id,feedback_id,programme,kind)
        db.execute("INSERT INTO career_offer VALUES (?,?,?,?,?,?,?)",(ref,company_id,feedback_id,programme,kind,capacity,snapshot))

def active(db,hr,ref):
    row=db.execute("SELECT company_id,feedback_id,programme,kind,capacity,evidence FROM career_offer WHERE ref=?",(career.ref(ref),)).fetchone()
    if not row:
        raise ValueError("Unknown offer")
    if evidence(db,hr,*row[:4])!=row[5]:
        raise PermissionError("Evidence changed")
    return row

def compare(db,hr,skills,ref,student,observations,requirements):
    career.guard(db)
    career.guard(skills)
    row=active(db,hr,ref)
    result=matching.compare(skills,row[2],career.ref(student),observations,requirements)
    return {**result,"offer_ref":ref,"student_ref":student,"requirements_verified":False}

def reserve(db,hr,ref,student,reviewer):
    career.guard(db)
    career.ref(student)
    career.ref(reviewer)
    if student==reviewer:
        raise ValueError("Separate reviewer required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=active(db,hr,ref)
        count=db.execute("SELECT count(*) FROM career_reservation WHERE offer_ref=?",(ref,)).fetchone()[0]
        if count>=row[4]:
            raise ValueError("Capacity exhausted")
        db.execute("INSERT INTO career_reservation VALUES (?,?,?)",(ref,student,reviewer))

def report(db,hr,programme):
    require_programme(programme)
    offers=[]
    for ref,capacity in db.execute("SELECT ref,capacity FROM career_offer WHERE programme=? ORDER BY ref",(programme,)):
        try:
            active(db,hr,ref)
            eligible=True
        except PermissionError:
            eligible=False
        count=db.execute("SELECT count(*) FROM career_reservation WHERE offer_ref=?",(ref,)).fetchone()[0]
        offers.append(dict(ref=ref,capacity=capacity,reserved=count,available=capacity-count if eligible else 0,eligible=eligible))
    return dict(synthetic=True,offers=offers,confirmed_placements=None,operational_authorized=False)
