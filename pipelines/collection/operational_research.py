"""Local single-operator research CLI. Real imports require separate local authorization."""
import argparse,hashlib,json,os,stat,tempfile
from pathlib import Path
from datetime import datetime,timezone
from pipelines.database.connection import ROOT,connect
from pipelines.database.market_migration import rehearse,validate_v2
from pipelines.collection.source_qualification import registry,qualified
from pipelines.collection.source_gateway import check
from pipelines.collection.research_v2 import guarded_reports
from pipelines.analysis.competency_taxonomy import load_taxonomy,validate_taxonomy
from pipelines.extraction.rule_engine import propose
from pipelines.collection.curriculum_import import check as check_curriculum

def now():
    return datetime.now(timezone.utc).isoformat()

def private(path,directory=False):
    s=path.lstat()
    if s.st_uid!=os.getuid() or s.st_mode & 0o077 or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)):
        raise PermissionError("Private owned path required")

def initialize(db):
    db.executescript((ROOT/"config/schema.sql").read_text())
    rehearse(db)
    taxonomy=load_taxonomy()
    validate_taxonomy(taxonomy)
    with db:
        db.executemany("INSERT INTO skills(code,label,category) VALUES (?,?,?)",[(r["code"],r["label"],r["category"]) for r in taxonomy["skills"]])
    install_audit(db)
    validate_v2(db)

def install_audit(db):
    # Optional operational extension, validated by the v2 validator.
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS operational_audit(id INTEGER PRIMARY KEY,operation TEXT NOT NULL,entity_ref TEXT NOT NULL,actor TEXT NOT NULL,detail TEXT NOT NULL,recorded_at TEXT NOT NULL) STRICT")
        db.execute("CREATE TRIGGER IF NOT EXISTS operational_audit_no_update BEFORE UPDATE ON operational_audit BEGIN SELECT RAISE(ABORT,'Append only'); END")
        db.execute("CREATE TRIGGER IF NOT EXISTS operational_audit_no_delete BEFORE DELETE ON operational_audit BEGIN SELECT RAISE(ABORT,'Append only'); END")

def event(db,kind,key,reason,decision="pending"):
    db.execute("INSERT INTO operational_audit(operation,entity_ref,actor,detail,recorded_at) VALUES (?,?,?,?,?)",(kind,str(key),"uid:"+str(os.getuid()),json.dumps(reason,ensure_ascii=False),now()))

def execute(db,command,data=None,authorized=False):
    validate_v2(db)
    if db.in_transaction:
        raise RuntimeError("Existing transaction denied")
    if data is not None and not isinstance(data,dict):
        raise ValueError("JSON object required")
    d=data or {}
    if command=="status":
        return {"jobs":db.execute("SELECT count(*) FROM job_ads").fetchone()[0],"skills":db.execute("SELECT count(*) FROM skills").fetchone()[0],"market_data_authorized":authorized,"personal_data_authorized":False}
    if command=="report":
        return guarded_reports(db)
    if command=="audit":
        return db.execute("SELECT * FROM operational_audit ORDER BY id").fetchall()+db.execute("SELECT * FROM validation_log ORDER BY id").fetchall()
    if command!="revoke" and authorized is not True:
        raise PermissionError("Real data gate closed")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='operational_audit'").fetchone():
        raise RuntimeError("Operational audit extension required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if command=="approve":
            source=d["source_id"]
            if not qualified(source,"manual",d) or d["scope"]!="job_research" or registry()[source]["type"]!="jobs":
                raise ValueError("Invalid permission")
            db.execute("INSERT INTO sources(name,base_url,terms_reviewed_at,collection_allowed) VALUES (?,?,?,1) ON CONFLICT(name) DO UPDATE SET terms_reviewed_at=excluded.terms_reviewed_at,collection_allowed=1",(source,registry()[source]["url"],d["reviewed_on"]))
            db.execute("INSERT INTO permission VALUES (?,'manual',?) ON CONFLICT(source_id,method) DO UPDATE SET record=excluded.record",(source,json.dumps(d)))
            event(db,command,source,d)
        elif command=="revoke":
            source=d["source_id"]
            db.execute("DELETE FROM permission WHERE source_id=? AND method='manual'",(source,))
            db.execute("UPDATE sources SET collection_allowed=0 WHERE name=?",(source,))
            if not isinstance(d["reason"],str) or not d["reason"].strip():
                raise ValueError("Revocation reason required")
            event(db,command,source,d["reason"])
        elif command=="import":
            source=d["source_id"]
            row=db.execute("SELECT id FROM sources WHERE name=?",(source,)).fetchone()
            if not row or not check(db,db,row[0],source,d["url"],"job_research"):
                raise PermissionError("Source denied")
            if d.get("privacy_reviewed") is not True or not all(isinstance(d[k],str) and 0<len(d[k].strip())<=200000 for k in ("title","description")):
                raise ValueError("Privacy review and text required")
            digest=hashlib.sha256(d["description"].encode()).hexdigest()
            if db.execute("SELECT 1 FROM job_ads WHERE original_url=? OR content_sha256=?",(d["url"],digest)).fetchone():
                raise ValueError("Duplicate evidence")
            jid=db.execute("INSERT INTO job_ads(source_id,original_url,title,description_original,city,collected_at,content_sha256) VALUES (?,?,?,?,?,?,?)",(row[0],d["url"],d["title"],d["description"],d.get("city"),now(),digest)).lastrowid
            snapshot=db.execute("SELECT record FROM permission WHERE source_id=? AND method='manual'",(source,)).fetchone()[0]
            db.execute("INSERT INTO ingestion_provenance VALUES (?,?,?,?)",(jid,source,snapshot,"uid:"+str(os.getuid())))
            event(db,command,jid,"Privacy review attested")
            return {"job_id":jid}
        elif command in ("review","extract","skill-review"):
            jid=d["job_id"]
            row=db.execute("SELECT j.source_id,j.original_url,j.description_original,j.validation_status,p.source_id FROM job_ads j JOIN ingestion_provenance p ON p.job_id=j.id WHERE j.id=?",(jid,)).fetchone()
            if not row or not check(db,db,row[0],row[4],row[1],"job_research"):
                raise PermissionError("Evidence unavailable")
            if command=="extract":
                if row[3]!="validated":
                    raise PermissionError("Review job first")
                return propose(row[2],dict(db.execute("SELECT code,label FROM skills")))
            decision=d["decision"]
            if decision not in ("validated","rejected") or not d["reviewer"].strip() or not d["reason"].strip():
                raise ValueError("Human review required")
            if command=="review":
                db.execute("UPDATE job_ads SET validation_status=? WHERE id=?",(decision,jid))
            else:
                if row[3]!="validated":
                    raise PermissionError("Review job first")
                candidates=propose(row[2],dict(db.execute("SELECT code,label FROM skills")))
                match=next((r for r in candidates if (r["skill_code"],r["start"],r["end"])==(d["skill_code"],d["start"],d["end"])),None)
                if match is None or d["level"] not in ("required","preferred","unknown"):
                    raise ValueError("Invalid evidence span")
                db.execute("INSERT INTO job_skills(job_id,skill_id,evidence_text,requirement_level,extraction_method,validation_status) VALUES (?,(SELECT id FROM skills WHERE code=?),?,?,'rule',?) ON CONFLICT(job_id,skill_id,evidence_text) DO UPDATE SET requirement_level=excluded.requirement_level,validation_status=excluded.validation_status",(jid,d["skill_code"],match["evidence_text"],d["level"],decision))
            key=jid
            entity="job_ads"
            if command=="skill-review":
                entity="job_skills"
                key=db.execute("SELECT j.id FROM job_skills j JOIN skills s ON s.id=j.skill_id WHERE j.job_id=? AND s.code=? AND j.evidence_text=?",(jid,d["skill_code"],match["evidence_text"])).fetchone()[0]
            db.execute("INSERT INTO validation_log(entity_type,entity_key,decision,reviewer_ref,reason) VALUES (?,?,?,?,?)",(entity,str(key),decision,d["reviewer"],d["reason"]))
            event(db,command,key,{"decision":decision})
        elif command=="curriculum":
            if d.get("verified") is not True:
                raise PermissionError("Official curriculum verification required")
            rows,totals=check_curriculum(d)
            if db.execute("SELECT 1 FROM curriculum_units WHERE programme_code=?",(d["programme"],)).fetchone():
                raise ValueError("Existing curriculum; no overwrite")
            for year,code,title,source,items in rows:
                uid=db.execute("INSERT INTO curriculum_units(programme_code,academic_year,unit_code,title,official_source) VALUES (?,?,?,?,?)",(d["programme"],year,code,title,source)).lastrowid
                db.executemany("INSERT INTO curriculum_sequences(unit_id,sequence_code,title,official_hours) VALUES (?,?,?,?)",[(uid,*item) for item in items])
            event(db,command,d["programme"],{"hours":totals,"source":d["official_source"]})
        elif command=="mapping":
            from pipelines.analysis.programme_registry import require_programme
            require_programme(d["programme"])
            row=db.execute("""SELECT s.id,s.title,k.id FROM curriculum_sequences s
                JOIN curriculum_units u ON u.id=s.unit_id CROSS JOIN skills k
                WHERE u.programme_code=? AND u.academic_year=? AND u.unit_code=?
                AND s.sequence_code=? AND k.code=?""",(d["programme"],d["year"],d["unit_code"],d["sequence_code"],d["skill_code"])).fetchone()
            if not row or not d["evidence_text"].strip() or d["evidence_text"] not in row[1]:
                raise ValueError("Invalid mapping evidence")
            decision=d["decision"]
            if decision not in ("pending","validated","rejected") or not d["reviewer"].strip() or not d["reason"].strip():
                raise ValueError("Review reference required")
            db.execute("INSERT INTO curriculum_skills(sequence_id,skill_id,evidence_text,validation_status) VALUES (?,?,?,?) ON CONFLICT(sequence_id,skill_id) DO UPDATE SET evidence_text=excluded.evidence_text,validation_status=excluded.validation_status",(row[0],row[2],d["evidence_text"],decision))
            db.execute("INSERT INTO validation_log(entity_type,entity_key,decision,reviewer_ref,reason) VALUES ('curriculum_skills',?,?,?,?)",(f"{row[0]}:{row[2]}",decision,d["reviewer"],d["reason"]))
        else:
            raise ValueError("Unknown command")
    return {"ok":True}

def copy_new(source,target):
    """Publish a validated snapshot without overwriting an existing file."""
    validate_v2(source)
    fd,name=tempfile.mkstemp(prefix=".research-",dir=target.parent)
    os.close(fd)
    temp=Path(name)
    try:
        dest=connect(temp)
        try:
            source.backup(dest)
            validate_v2(dest)
        finally:
            dest.close()
        os.link(temp,target)
    finally:
        temp.unlink()

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["init","status","approve","revoke","import","review","extract","skill-review","curriculum","mapping","report","audit","backup","restore-check"])
    p.add_argument("file",nargs="?",type=Path)
    a=p.parse_args()
    folder=ROOT/"data/database"
    private(folder,True)
    if folder.resolve()!=folder:
        raise PermissionError("Symlink directory denied")
    path=folder/"research-v2.sqlite3"
    if a.command in ("init","status","report","audit","backup") and a.file is not None:
        p.error("Unexpected input file")
    if a.command=="init":
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
        db=connect(path)
        memory=connect(":memory:")
        try:
            initialize(memory)
            memory.backup(db)
            validate_v2(db)
        except Exception:
            db.close()
            path.unlink()
            raise
        finally:
            memory.close()
            db.close()
        print("Initialized isolated research database")
        return
    private(path)
    db=connect(path)
    try:
        if a.command=="backup":
            validate_v2(db)
            dest=ROOT/"backups"
            private(dest,True)
            if dest.resolve()!=dest: raise PermissionError("Symlink directory denied")
            target=dest/("research-"+datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")+".sqlite3")
            copy_new(db,target)
            result={"backup":str(target)}
        elif a.command=="restore-check":
            if not a.file:
                raise ValueError("Backup path required")
            dest=ROOT/"backups"
            private(dest,True)
            private(a.file)
            if dest.resolve()!=dest or a.file.resolve().parent!=dest:
                raise PermissionError("Use local private backup")
            source=connect(a.file)
            try:
                target=dest/("restore-check-"+datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")+".sqlite3")
                copy_new(source,target)
                result={"restored_candidate":str(target),"active_database_replaced":False}
            finally:
                source.close()
        else:
            data=None
            if a.file:
                private(ROOT/"config/private",True)
                private(a.file)
                if not a.file.resolve().is_relative_to(ROOT/"config/private") or a.file.stat().st_size>2000000:
                    raise PermissionError("Use private local JSON input")
                data=json.loads(a.file.read_text())
            # No activation mechanism shipped until explicit operational approval.
            result=execute(db,a.command,data,authorized=False)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally: db.close()

if __name__=="__main__":
    main()
