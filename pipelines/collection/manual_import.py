"""Manual research ingestion; no network access or automatic collection."""
import hashlib
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlsplit

def checked_url(value):
    p = urlsplit(value)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Invalid source URL")
    return value

def register_source(db, name, base_url):
    with db:
        return db.execute("INSERT INTO sources(name,base_url) VALUES (?,?)",
                          (name.strip(), checked_url(base_url))).lastrowid

def import_job(db, source_id, url, title, description, city=None):
    # Legacy fixtures are supported only in an isolated in-memory database.
    if any(row[2] for row in db.execute("PRAGMA database_list")):
        raise PermissionError("Persistent legacy import disabled")
    checked_url(url)
    if not title.strip() or not description.strip():
        raise ValueError("Title and original description required")
    digest = hashlib.sha256(description.encode("utf-8")).hexdigest()
    with db:
        source = db.execute("SELECT base_url,collection_allowed,terms_reviewed_at FROM sources WHERE id=?", (source_id,)).fetchone()
        if not source or source[1] != 1 or not source[2]:
            raise PermissionError("Source review and permission required")
        if urlsplit(source[0]).hostname != urlsplit(url).hostname:
            raise ValueError("URL host differs from registered source")
        if db.execute("SELECT 1 FROM job_ads WHERE original_url=?", (url,)).fetchone():
            raise ValueError("Duplicate URL")
        if db.execute("SELECT 1 FROM job_ads WHERE content_sha256=?", (digest,)).fetchone():
            raise ValueError("Duplicate content; review manually")
        return db.execute("""INSERT INTO job_ads(source_id,original_url,title,description_original,city,collected_at,content_sha256)
            VALUES (?,?,?,?,?,?,?)""", (source_id,url,title.strip(),description,city,datetime.now(timezone.utc).isoformat(),digest)).lastrowid

def audit(db):
    rows = db.execute("SELECT id,description_original,content_sha256 FROM job_ads")
    invalid = [i for i,desc,digest in rows if hashlib.sha256(desc.encode("utf-8")).hexdigest()!=digest]
    return {"jobs":db.execute("SELECT count(*) FROM job_ads").fetchone()[0],
            "invalid_hash_ids":invalid,
            "statuses":dict(db.execute("SELECT validation_status,count(*) FROM job_ads GROUP BY validation_status"))}
