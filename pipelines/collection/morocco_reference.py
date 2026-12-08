"""Offline REM/REC normalized reference validation; no document download."""
import hashlib
import json
from urllib.parse import urlsplit
from pipelines.analysis.programme_registry import require_programme

def nonblank(value):
    return isinstance(value,str) and bool(value.strip())

def validate_document(data):
    if not isinstance(data,dict) or set(data)!={"document_id","kind","title","publisher","version","url","sha256","occupations"}:
        raise ValueError("Invalid document")
    if any(not nonblank(data[k]) for k in ("document_id","title","publisher","version","url","sha256")) or data["kind"] not in ("REM","REC"):
        raise ValueError("Missing provenance")
    u=urlsplit(data["url"])
    if u.scheme!="https" or not u.hostname or u.username or u.password:
        raise ValueError("Invalid source URL")
    if len(data["sha256"])!=64 or any(c not in "0123456789abcdef" for c in data["sha256"]):
        raise ValueError("Invalid document digest")
    if not isinstance(data["occupations"],list) or not data["occupations"]:
        raise ValueError("Occupations required")
    codes=set()
    for row in data["occupations"]:
        if not isinstance(row,dict) or set(row)!={"code","title","activities","competencies","page"}:
            raise ValueError("Invalid occupation")
        if not nonblank(row["code"]) or not nonblank(row["title"]) or row["code"] in codes or type(row["page"]) is not int or row["page"]<1:
            raise ValueError("Invalid occupation identity")
        codes.add(row["code"])
        for field in ("activities","competencies"):
            if not isinstance(row[field],list):
                raise ValueError("Invalid reference list")
            for item in row[field]:
                if not isinstance(item,dict) or set(item)!={"text","page"} or not nonblank(item["text"]) or type(item["page"]) is not int or item["page"]<1:
                    raise ValueError("Page evidence required")
    return {"document_id":data["document_id"],"occupations":len(codes),"normalized_sha256":hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),"status":"pending_review","market_demand_inferred":False}

def propose_mapping(data,programme,occupation_code,reason):
    validate_document(data)
    require_programme(programme)
    if occupation_code not in {r["code"] for r in data["occupations"]} or not nonblank(reason):
        raise ValueError("Invalid mapping")
    return {"programme":programme,"document_id":data["document_id"],"document_version":data["version"],"occupation_code":occupation_code,"reason":reason,"status":"pending_review","employment_guarantee":False}
