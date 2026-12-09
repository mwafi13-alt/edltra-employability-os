"""Rehearse a versioned migration on disposable databases, never operational data."""
import sqlite3
from pipelines.database.validate import validate,EXPECTED

def rehearse(db):
    if db.in_transaction or any(r[2] for r in db.execute("PRAGMA database_list")):
        raise PermissionError("In-memory rehearsal only")
    validate(db)
    if db.execute("SELECT count(*) FROM job_ads").fetchone()[0]:
        raise PermissionError("Existing job evidence requires separate migration review")
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE permission(source_id TEXT NOT NULL,method TEXT NOT NULL,record TEXT NOT NULL,PRIMARY KEY(source_id,method)) STRICT")
        db.execute("CREATE TABLE ingestion_provenance(job_id INTEGER PRIMARY KEY REFERENCES job_ads(id),source_id TEXT NOT NULL,permission_snapshot TEXT NOT NULL,actor TEXT NOT NULL) STRICT")
        db.execute("CREATE TABLE market_schema(version INTEGER PRIMARY KEY CHECK(version=2)) STRICT")
        db.execute("INSERT INTO market_schema VALUES (2)")
        db.execute("PRAGMA user_version=2")
        validate_v2(db)

def validate_v2(db):
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    base=EXPECTED|{"permission","ingestion_provenance","market_schema"}
    if tables not in (base,base|{"operational_audit"}):
        raise RuntimeError("Unexpected tables")
    if "operational_audit" in tables:
        columns=[r[1] for r in db.execute("PRAGMA table_info(operational_audit)")]
        triggers={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='operational_audit'")}
        if columns!=["id","operation","entity_ref","actor","detail","recorded_at"] or triggers!={"operational_audit_no_update","operational_audit_no_delete"}:
            raise RuntimeError("Invalid operational audit extension")
    if db.execute("PRAGMA user_version").fetchone()!=(2,) or db.execute("SELECT version FROM market_schema").fetchall()!=[(2,)]:
        raise RuntimeError("Unexpected version")
    if db.execute("PRAGMA foreign_keys").fetchone()!=(1,) or db.execute("PRAGMA foreign_key_check").fetchone() or db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise RuntimeError("Integrity failure")

def readiness():
    return {"migration_rehearsal_available":True,"operational_migration_authorized":False,
            "market_data_authorized":False,"personal_data_authorized":False,
            "identity_verified":False,"source_terms_verified":False}
