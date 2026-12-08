from .connection import ROOT, DATABASE, connect
from .validate import validate

def initialize(path=DATABASE):
    path = path.resolve()
    if path != DATABASE.resolve():
        raise ValueError("Only the project research database is supported")
    if not path.parent.is_dir():
        raise RuntimeError("Database directory missing")
    conn = connect(path)
    try:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        if not tables:
            conn.executescript((ROOT / "config/schema.sql").read_text(encoding="utf-8"))
        validate(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    initialize()
    print("DATABASE_INITIALIZATION: PASS")
