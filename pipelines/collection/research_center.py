"""Local research operations CLI. No network access."""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from pipelines.database.connection import ROOT, connect
from pipelines.database.validate import validate
from .manual_import import register_source, import_job, audit

def required(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Nonempty text required")
    return value.strip()

def approve_source(db, source_id, reviewer, reason):
    reviewer, reason = required(reviewer), required(reason)
    with db:
        if db.execute("UPDATE sources SET collection_allowed=1,terms_reviewed_at=? WHERE id=?",
                      (datetime.now(timezone.utc).isoformat(),source_id)).rowcount != 1:
            raise ValueError("Unknown source")
        # Source approval evidence is stored separately by the operator.
    return {"source_id":source_id,"reviewer":reviewer,"reason":reason}

def review_job(db, job_id, decision, reviewer, reason):
    reviewer, reason = required(reviewer), required(reason)
    if decision not in ("validated","rejected","pending"):
        raise ValueError("Invalid decision")
    with db:
        if db.execute("UPDATE job_ads SET validation_status=? WHERE id=?",(decision,job_id)).rowcount != 1:
            raise ValueError("Unknown job")
        db.execute("INSERT INTO validation_log(entity_type,entity_key,decision,reviewer_ref,reason) VALUES ('job_ads',?,?,?,?)",
                   (str(job_id),decision,reviewer,reason))

def bulk_import(db, rows):
    if not isinstance(rows,list):
        raise ValueError("Expected JSON array")
    results=[]
    for index,row in enumerate(rows,1):
        try:
            if not isinstance(row,dict):
                raise ValueError("Expected object")
            job_id=import_job(db,**row)
            results.append({"row":index,"job_id":job_id})
        except (ValueError,TypeError,PermissionError,AttributeError) as exc:
            results.append({"row":index,"error":type(exc).__name__})
    return results

def export_validated(db, filename):
    if Path(filename).name != filename or not filename.endswith(".csv"):
        raise ValueError("Use a simple CSV filename")
    folder=ROOT/"data/exports"
    if folder.resolve()!=folder or not folder.is_dir():
        raise ValueError("Export directory missing or redirected")
    cursor=db.execute("SELECT id,title,city,original_url,collected_at FROM job_ads WHERE validation_status='validated' ORDER BY id")
    with (folder/filename).open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow([c[0] for c in cursor.description])
        for row in cursor:
            writer.writerow([("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v) for v in row])
    return str(folder/filename)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("dashboard")
    sub.add_parser("sources")
    s=sub.add_parser("register"); s.add_argument("name"); s.add_argument("url")
    s=sub.add_parser("approve"); s.add_argument("id",type=int); s.add_argument("reviewer"); s.add_argument("reason")
    s=sub.add_parser("import-json"); s.add_argument("file",type=Path)
    s=sub.add_parser("review"); s.add_argument("id",type=int); s.add_argument("decision",choices=["validated","rejected","pending"]); s.add_argument("reviewer"); s.add_argument("reason")
    s=sub.add_parser("export"); s.add_argument("filename")
    args=p.parse_args()
    db=connect()
    try:
        validate(db)
        if args.command=="dashboard":
            result=audit(db)
            result["target"]=json.loads((ROOT/"config/project.json").read_text())["research"]["target_job_ads"]
        elif args.command=="sources":
            result=db.execute("SELECT id,name,base_url,collection_allowed,terms_reviewed_at FROM sources ORDER BY id").fetchall()
        elif args.command=="register": result=register_source(db,args.name,args.url)
        elif args.command=="approve": result=approve_source(db,args.id,args.reviewer,args.reason)
        elif args.command=="import-json": result=bulk_import(db,json.loads(args.file.read_text(encoding="utf-8")))
        elif args.command=="review": result=review_job(db,args.id,args.decision,args.reviewer,args.reason)
        else: result=export_validated(db,args.filename)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
