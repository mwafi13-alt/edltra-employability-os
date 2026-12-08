"""Read-only source permission intersection; no collection authorization."""
import json
from urllib.parse import urlsplit
from pipelines.collection.source_qualification import qualified, registry

def check(job_db, reference_db, legacy_id, source_id, url, purpose):
    """Both stores must agree. Exact scope token, HTTPS origin, current permission."""
    if type(legacy_id) is not int or purpose != "job_research" or not isinstance(source_id,str) or not isinstance(url,str):
        return False
    candidate=registry().get(source_id)
    if not candidate or candidate["type"]!="jobs":
        return False
    try:
        def origin(value):
            p=urlsplit(value)
            if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (None,443):
                return None
            return p.hostname
        host=origin(url)
        if not host or host!=origin(candidate["url"]):
            return False
        row=job_db.execute("SELECT base_url,collection_allowed,terms_reviewed_at FROM sources WHERE id=?",(legacy_id,)).fetchone()
        if not row or row[1]!=1 or not row[2] or origin(row[0])!=host:
            return False
        permission=reference_db.execute("SELECT record FROM permission WHERE source_id=? AND method='manual'",(source_id,)).fetchone()
        if not permission:
            return False
        record=json.loads(permission[0])
        return bool(qualified(source_id,"manual",record) and record["scope"]==purpose)
    except (ValueError,TypeError):
        return False

def readiness():
    return {"permission_intersection_available":True,"collection_authorized":False,
            "legacy_bypass_closed":False,"authentication_integrated":False}
