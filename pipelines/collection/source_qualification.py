"""Offline candidate registry and conservative qualification checks."""
import json
from datetime import date
from urllib.parse import urlsplit
from pipelines.database.connection import ROOT

TYPES={"jobs","reference","official","strategy","regional","press"}
METHODS={"manual","rss","api","download"}
def registry():
    data=json.loads((ROOT/"config/source_candidates.json").read_text())
    rows={}
    for row in data["sources"]:
        u=urlsplit(row["url"])
        if row["id"] in rows or row["type"] not in TYPES or u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("Invalid candidate")
        rows[row["id"]]=row
    return rows

def qualified(source_id,method,record,today=None):
    """Advisory gate only; no network or legacy collector authorization."""
    if source_id not in registry() or method not in METHODS or not isinstance(record,dict):
        return False
    if record.get("source_id")!=source_id or record.get("method")!=method or record.get("decision")!="approved":
        return False
    if any(not isinstance(record.get(k),str) or not record[k].strip() for k in ("reviewer","permission_reference","license","scope")):
        return False
    try:
        reviewed=date.fromisoformat(record["reviewed_on"])
        expires=date.fromisoformat(record["expires_on"])
    except (ValueError,TypeError,KeyError):
        return False
    now=today or date.today()
    return reviewed<=now<=expires

def dashboard():
    return {"status":"candidate_registry_only","automatic_collection":False,"sources":[dict(row,qualification="unverified",collection_allowed=False) for row in registry().values()]}

if __name__=="__main__":
    print(json.dumps(dashboard(),indent=2))
