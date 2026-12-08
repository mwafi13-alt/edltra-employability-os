"""Persist operator-asserted permissions in the separate local reference store."""
import json
from pipelines.collection.source_qualification import qualified,registry,METHODS

def save_permission(db,record):
    source,method=record.get("source_id"),record.get("method")
    if not qualified(source,method,record):
        raise PermissionError("Current scoped permission required")
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    with db:
        db.execute("INSERT INTO permission VALUES (?,?,?) ON CONFLICT(source_id,method) DO UPDATE SET record=excluded.record",(source,method,json.dumps(record,sort_keys=True)))

def revoke(db,source,method):
    if source not in registry() or method not in METHODS or db.in_transaction:
        raise ValueError("Invalid revocation")
    with db:
        db.execute("DELETE FROM permission WHERE source_id=? AND method=?",(source,method))

def allowed(db,source,method):
    row=db.execute("SELECT record FROM permission WHERE source_id=? AND method=?",(source,method)).fetchone()
    return bool(row and qualified(source,method,json.loads(row[0])))
