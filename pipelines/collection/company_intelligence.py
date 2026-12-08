"""Local company research store. No network or production integration."""
import sqlite3
import json
import unicodedata
from datetime import date
from pipelines.database.connection import ROOT
from pipelines.analysis.programme_registry import require_programme
from pipelines.analysis.strategic_evidence import validate_observation
from pipelines.collection.source_qualification import qualified

SCHEMA="""
CREATE TABLE IF NOT EXISTS company(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL,
 sector TEXT NOT NULL, identity_key TEXT NOT NULL UNIQUE,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','validated','rejected'))
);
CREATE TABLE IF NOT EXISTS signal(
 id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES company(id),
 observation TEXT NOT NULL, UNIQUE(company_id,observation)
);
CREATE TABLE IF NOT EXISTS opportunity(
 id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES company(id),
 signal_id INTEGER NOT NULL REFERENCES signal(id), programme TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('internship','employment','continuing_education')),
 reason TEXT NOT NULL, UNIQUE(company_id,signal_id,programme,kind)
);
CREATE TABLE IF NOT EXISTS review(
 id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES company(id),
 decision TEXT NOT NULL CHECK(decision IN ('validated','rejected')),
 reviewer TEXT NOT NULL, reason TEXT NOT NULL, reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
def initialize(db):
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)

def open_local():
    folder=ROOT/"data/database"
    path=folder/"company_intelligence.sqlite3"
    if folder.resolve()!=folder or path.resolve()!=path or not folder.is_dir():
        raise ValueError("Local database path required")
    db=sqlite3.connect(path)
    initialize(db)
    return db

def clean(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Nonblank text required")
    return " ".join(value.split())

def independent(db):
    if db.in_transaction or db.execute("PRAGMA foreign_keys").fetchone()[0]!=1:
        raise RuntimeError("Independent transaction with foreign keys required")

def register(db,name,city,sector):
    independent(db)
    name,city,sector=map(clean,(name,city,sector))
    key=json.dumps([unicodedata.normalize("NFKC",v).casefold() for v in (name,city)],ensure_ascii=False)
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT id,sector FROM company WHERE identity_key=?",(key,)).fetchone()
        if row:
            if row[1]!=sector:
                raise ValueError("Sector conflict requires review")
            return row[0]
        return db.execute("INSERT INTO company(name,city,sector,identity_key) VALUES (?,?,?,?)",(name,city,sector,key)).lastrowid

def record_signal(db,company_id,observation,permission):
    independent(db)
    item=validate_observation(observation)
    if not qualified(item["source_id"],"manual",permission):
        raise PermissionError("Current manual permission required")
    payload=json.dumps(item,sort_keys=True,ensure_ascii=False)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO signal(company_id,observation) VALUES (?,?) ON CONFLICT(company_id,observation) DO NOTHING",(company_id,payload))
        return db.execute("SELECT id FROM signal WHERE company_id=? AND observation=?",(company_id,payload)).fetchone()[0]

def review_company(db,company_id,decision,reviewer,reason):
    independent(db)
    if decision not in ("validated","rejected"):
        raise ValueError("Invalid decision")
    reviewer,reason=map(clean,(reviewer,reason))
    with db:
        if db.execute("UPDATE company SET status=? WHERE id=?",(decision,company_id)).rowcount!=1:
            raise ValueError("Unknown company")
        db.execute("INSERT INTO review(company_id,decision,reviewer,reason) VALUES (?,?,?,?)",(company_id,decision,reviewer,reason))

def propose(db,company_id,signal_id,programme,kind,reason):
    independent(db)
    require_programme(programme)
    reason=clean(reason)
    if kind not in ("internship","employment","continuing_education"):
        raise ValueError("Invalid opportunity kind")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM signal JOIN company ON company.id=signal.company_id WHERE signal.id=? AND company.id=? AND company.status!='rejected'",(signal_id,company_id)).fetchone():
            raise ValueError("Matching signal and non-rejected company required")
        db.execute("INSERT INTO opportunity(company_id,signal_id,programme,kind,reason) VALUES (?,?,?,?,?) ON CONFLICT(company_id,signal_id,programme,kind) DO NOTHING",(company_id,signal_id,programme,kind,reason))
        row=db.execute("SELECT id,reason FROM opportunity WHERE company_id=? AND signal_id=? AND programme=? AND kind=?",(company_id,signal_id,programme,kind)).fetchone()
        if row[1]!=reason:
            raise ValueError("Conflicting proposal")
        return row[0]

def dashboard(db):
    return {"companies":dict(db.execute("SELECT status,count(*) FROM company GROUP BY status")),"pending_signals":db.execute("SELECT count(*) FROM signal").fetchone()[0],"unconfirmed_opportunities":dict(db.execute("SELECT kind,count(*) FROM opportunity JOIN company ON company.id=opportunity.company_id WHERE company.status!='rejected' GROUP BY kind")),"confirmed_partnerships":None,"market_demand_inferred":False}
