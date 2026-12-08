"""Separate offline reference store; no network or production database access."""
import sqlite3
from pipelines.database.connection import ROOT

SCHEMA = """
CREATE TABLE IF NOT EXISTS permission (
 source_id TEXT NOT NULL, method TEXT NOT NULL, record TEXT NOT NULL,
 PRIMARY KEY(source_id,method)
);
CREATE TABLE IF NOT EXISTS release (
 version TEXT PRIMARY KEY, source_url TEXT NOT NULL, manifest_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS concept (
 version TEXT NOT NULL REFERENCES release(version), uri TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('occupation','skill')),
 PRIMARY KEY(version,uri)
);
CREATE TABLE IF NOT EXISTS label (
 version TEXT NOT NULL, uri TEXT NOT NULL, language TEXT NOT NULL, text TEXT NOT NULL,
 PRIMARY KEY(version,uri,language),
 FOREIGN KEY(version,uri) REFERENCES concept(version,uri)
);
CREATE TABLE IF NOT EXISTS relation (
 version TEXT NOT NULL, occupation TEXT NOT NULL, skill TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('essential','optional')),
 PRIMARY KEY(version,occupation,skill,kind),
 FOREIGN KEY(version,occupation) REFERENCES concept(version,uri),
 FOREIGN KEY(version,skill) REFERENCES concept(version,uri)
);
"""
def initialize(db):
    if db.in_transaction:
        raise RuntimeError("Independent transaction required")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)

def open_local():
    folder=ROOT/"data/database"
    path=folder/"reference.sqlite3"
    if folder.resolve()!=folder or path.resolve()!=path or not folder.is_dir():
        raise ValueError("Local database path required")
    db=sqlite3.connect(path)
    initialize(db)
    return db
