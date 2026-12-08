"""Integrated synthetic ingestion using existing job schema in memory only."""
import json
from pipelines.collection.source_gateway import check
from pipelines.collection.manual_import import import_job
from pipelines.analysis.security_policy import authorize
from pipelines.database.connection import ROOT,connect

def create_lab():
    db=connect(":memory:")
    db.executescript((ROOT/"config/schema.sql").read_text())
    db.executescript("""
    CREATE TABLE permission(source_id TEXT,method TEXT,record TEXT,
      PRIMARY KEY(source_id,method));
    CREATE TABLE ingestion_provenance(job_id INTEGER PRIMARY KEY REFERENCES job_ads(id),
      source_id TEXT NOT NULL, permission_snapshot TEXT NOT NULL, actor TEXT NOT NULL);
    """)
    return db

def ingest(db,principal,legacy_id,source_id,url,title,description):
    if any(row[2] for row in db.execute("PRAGMA database_list")) or db.in_transaction:
        raise PermissionError("Isolated lab required")
    if not authorize(principal,"evidence.submit","TS_GTL","INTERNAL"):
        raise PermissionError("Denied")
    # Existing import_job owns its transaction; use a savepoint-free direct insert
    # so permission and provenance are committed together.
    import hashlib
    from datetime import datetime,timezone
    if not isinstance(title,str) or not title.startswith("DEMO-") or not isinstance(description,str) or not description.startswith("DEMO-"):
        raise ValueError("Synthetic fixture required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not check(db,db,legacy_id,source_id,url,"job_research"):
            raise PermissionError("Source denied")
        digest=hashlib.sha256(description.encode()).hexdigest()
        if db.execute("SELECT 1 FROM job_ads WHERE original_url=? OR content_sha256=?",(url,digest)).fetchone():
            raise ValueError("Duplicate evidence")
        snapshot=db.execute("SELECT record FROM permission WHERE source_id=? AND method='manual'",(source_id,)).fetchone()[0]
        job=db.execute("INSERT INTO job_ads(source_id,original_url,title,description_original,collected_at,content_sha256) VALUES (?,?,?,?,?,?)",(legacy_id,url,title,description,datetime.now(timezone.utc).isoformat(),digest)).lastrowid
        db.execute("INSERT INTO ingestion_provenance VALUES (?,?,?,?)",(job,source_id,snapshot,principal.ref))
    return job
