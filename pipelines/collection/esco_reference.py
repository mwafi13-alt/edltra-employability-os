"""Import a normalized, locally prepared ESCO reference package, not raw vendor CSV."""
import hashlib
import json
import re
from pipelines.collection.reference_governance import allowed

def import_release(db,data):
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    if not isinstance(data,dict) or set(data)!={"version","source_url","concepts","relations"}:
        raise ValueError("Invalid package")
    version=data["version"]
    if not isinstance(version,str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}",version):
        raise ValueError("Invalid version")
    if not isinstance(data["source_url"],str) or not data["source_url"].startswith("https://esco.ec.europa.eu/"):
        raise ValueError("Official source reference required")
    digest=hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not allowed(db,"ESCO","download"):
            raise PermissionError("Current ESCO download permission required")
        old=db.execute("SELECT manifest_sha256 FROM release WHERE version=?",(version,)).fetchone()
        if old:
            if old[0]!=digest:
                raise ValueError("Release conflict")
            return {"status":"existing","version":version}
        db.execute("INSERT INTO release VALUES (?,?,?)",(version,data["source_url"],digest))
        kinds={}
        for row in data["concepts"]:
            uri,kind,labels=row["uri"],row["kind"],row["labels"]
            if not isinstance(uri,str) or not re.fullmatch(r"https?://data\.europa\.eu/esco/(occupation|skill)/[A-Za-z0-9-]+",uri) or uri.split("/")[-2]!=kind or uri in kinds:
                raise ValueError("Invalid concept")
            if not isinstance(labels,dict) or not labels:
                raise ValueError("Labels required")
            kinds[uri]=kind
            db.execute("INSERT INTO concept VALUES (?,?,?)",(version,uri,kind))
            for lang,label in labels.items():
                if not re.fullmatch(r"[a-z]{2,3}",lang) or not isinstance(label,str) or not label.strip():
                    raise ValueError("Invalid label")
                db.execute("INSERT INTO label VALUES (?,?,?,?)",(version,uri,lang,label))
        if set(kinds.values())!={"occupation","skill"}:
            raise ValueError("Both concept kinds required")
        for row in data["relations"]:
            occ,skill,kind=row["occupation"],row["skill"],row["kind"]
            if kinds.get(occ)!="occupation" or kinds.get(skill)!="skill":
                raise ValueError("Invalid relation endpoints")
            db.execute("INSERT INTO relation VALUES (?,?,?,?)",(version,occ,skill,kind))
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Foreign key failure")
    return {"status":"imported","version":version,"concepts":len(kinds),"market_demand_inferred":False}

def search(db,version,language,query,limit=50):
    if type(limit) is not int or not 1<=limit<=200 or not isinstance(query,str) or not query.strip():
        raise ValueError("Invalid search")
    return db.execute("SELECT c.uri,c.kind,l.text FROM concept c JOIN label l ON c.version=l.version AND c.uri=l.uri WHERE c.version=? AND l.language=? AND instr(lower(l.text),lower(?))>0 ORDER BY l.text,c.uri LIMIT ?",(version,language,query,limit)).fetchall()
