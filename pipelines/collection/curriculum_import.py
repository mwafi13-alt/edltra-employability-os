"""Local curriculum import, with explicit operator verification and no overwrites."""
import argparse
import json
from pathlib import Path
from pipelines.database.connection import connect, ROOT
from pipelines.database.validate import validate
from pipelines.analysis.programme_registry import require_programme

def nonempty(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Nonempty text required")
    return value.strip()

def check(data):
    require_programme(data.get("programme"))
    source = nonempty(data["official_source"])
    units = data["units"]
    if not isinstance(units,list) or not units:
        raise ValueError("Units required")
    totals = {1:0,2:0}
    keys = set()
    rows = []
    for unit in units:
        year = unit["year"]
        if type(year) is not int or year not in totals:
            raise ValueError("Invalid academic year")
        code,title = nonempty(unit["code"]),nonempty(unit["title"])
        key = (year,code)
        if key in keys:
            raise ValueError("Duplicate unit")
        keys.add(key)
        sequences = unit["sequences"]
        if not isinstance(sequences,list) or not sequences:
            raise ValueError("Sequences required")
        seen = set()
        items = []
        for seq in sequences:
            sc,st = nonempty(seq["code"]),nonempty(seq["title"])
            hours = seq["hours"]
            if sc in seen or type(hours) is not int or hours < 0:
                raise ValueError("Duplicate sequence or invalid integer hours")
            seen.add(sc)
            totals[year] += hours
            items.append((sc,st,hours))
        rows.append((year,code,title,source,items))
    expected = data["expected_hours"]
    if set(expected) != {"1","2"} or any(type(expected[str(y)]) is not int or expected[str(y)] <= 0 or expected[str(y)] != totals[y] for y in totals):
        raise ValueError("Annual hours mismatch")
    return rows,totals

def import_curriculum(db,data,verified=False):
    if verified is not True:
        raise PermissionError("Operator verification required")
    rows,totals = check(data)
    programme = data["programme"]
    if db.in_transaction:
        raise RuntimeError("Import requires independent transaction")
    validate(db)
    inserted = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing_keys = set(db.execute("SELECT academic_year,unit_code FROM curriculum_units WHERE programme_code=?",(programme,)))
        if existing_keys - {(r[0],r[1]) for r in rows}:
            raise ValueError("Existing units absent from input")
        for year,code,title,source,items in rows:
            row = db.execute("SELECT id,title,official_source FROM curriculum_units WHERE programme_code=? AND academic_year=? AND unit_code=?",(programme,year,code)).fetchone()
            if row is None:
                uid = db.execute("INSERT INTO curriculum_units(programme_code,academic_year,unit_code,title,official_source) VALUES (?,?,?,?,?)",(programme,year,code,title,source)).lastrowid
            else:
                uid = row[0]
                if row[1:] != (title,source):
                    raise ValueError("Unit conflict")
            old = dict((c,(t,h)) for c,t,h in db.execute("SELECT sequence_code,title,official_hours FROM curriculum_sequences WHERE unit_id=?",(uid,)))
            if set(old)-{i[0] for i in items}:
                raise ValueError("Existing sequences absent from input")
            for sc,st,hours in items:
                if sc in old:
                    if old[sc] != (st,hours):
                        raise ValueError("Sequence conflict")
                else:
                    db.execute("INSERT INTO curriculum_sequences(unit_id,sequence_code,title,official_hours) VALUES (?,?,?,?)",(uid,sc,st,hours))
                    inserted += 1
        validate(db)
    return {"inserted_sequences":inserted,"hours":totals}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--apply-verified",action="store_true")
    a=p.parse_args()
    path=a.file.resolve()
    folder=(ROOT/"data/curriculum").resolve()
    if folder != ROOT/"data/curriculum" or not path.is_relative_to(folder):
        raise ValueError("Use local data/curriculum directory")
    data=json.loads(path.read_text(encoding="utf-8"))
    rows,totals=check(data)
    result={"units":len(rows),"sequences":sum(len(r[4]) for r in rows),"hours":totals,"mode":"dry-run"}
    if a.apply_verified:
        db=connect()
        try:
            result.update(import_curriculum(db,data,verified=True))
            result["mode"]="applied"
        finally:
            db.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
