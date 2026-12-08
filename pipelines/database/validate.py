EXPECTED = set("schema_metadata sources employers occupations job_ads skills job_skills curriculum_units curriculum_sequences curriculum_skills missions mission_skills employer_feedback validation_log".split())

def validate(conn):
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    if tables != EXPECTED:
        raise RuntimeError("Unexpected schema tables")
    if conn.execute("PRAGMA user_version").fetchone() != (1,):
        raise RuntimeError("Unexpected schema version")
    if conn.execute("SELECT version FROM schema_metadata").fetchall() != [('1.0.0',)]:
        raise RuntimeError("Unexpected metadata version")
    if conn.execute("PRAGMA foreign_keys").fetchone() != (1,):
        raise RuntimeError("Foreign keys disabled")
    if conn.execute("PRAGMA integrity_check").fetchall() != [('ok',)]:
        raise RuntimeError("Integrity check failed")
    if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise RuntimeError("Foreign key violation")
