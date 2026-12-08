"""Evidence comparison, not automatic curriculum change."""
from pipelines.analysis.demand_analytics import report
from pipelines.analysis.programme_registry import require_programme

def compare(db,programme="TS_GTL",city=None,entry_level=True,since=None,until=None):
    require_programme(programme)
    demand=report(db,city,entry_level,since,until)
    observed={r["skill_code"]:r for r in demand["skills"]}
    mappings={}
    for code,seq,status,evidence in db.execute("""SELECT s.code,c.sequence_id,c.validation_status,c.evidence_text
        FROM curriculum_skills c JOIN skills s ON s.id=c.skill_id
        JOIN curriculum_sequences q ON q.id=c.sequence_id
        JOIN curriculum_units u ON u.id=q.unit_id
        WHERE u.programme_code=? ORDER BY s.code,c.sequence_id""",(programme,)):
        mappings.setdefault(code,[]).append({"sequence_id":seq,"status":status,"evidence":evidence})
    sequence_count=db.execute("""SELECT COUNT(*) FROM curriculum_sequences q JOIN curriculum_units u ON u.id=q.unit_id WHERE u.programme_code=?""",(programme,)).fetchone()[0]
    rows=[]
    for code,label in db.execute("SELECT code,label FROM skills ORDER BY code"):
        links=mappings.get(code,[])
        validated=[x for x in links if x["status"]=="validated"]
        pending=[x for x in links if x["status"]=="pending"]
        market=observed.get(code)
        if not sequence_count or not demand["ads_with_validated_skill_evidence"]:
            status="insufficient_evidence"
        elif market and validated:
            status="documented_overlap"
        elif pending:
            status="pending_validation"
        elif market:
            status="review_needed"
        elif validated:
            status="no_observed_demand"
        else:
            status="insufficient_evidence"
        rows.append({"skill_code":code,"label":label,"status":status,"market_observation":market,
                     "validated_curriculum_links":validated,"pending_curriculum_links":pending,
                     "proposed_action":{"review_needed":"review_curriculum_and_market_relevance",
                     "pending_validation":"review_pending_mapping",
                     "documented_overlap":"review_practical_assessment",
                     "no_observed_demand":"retain_and_review_evidence",
                     "insufficient_evidence":"collect_and_validate_evidence"}[status],
                     "decision_status":"not_decided"})
    return {"programme":programme,"market_scope":"not_programme_filtered","filters":demand["filters"],
            "selected_ads":demand["selected_ads"],"ads_with_validated_skill_evidence":demand["ads_with_validated_skill_evidence"],
            "curriculum_sequences":sequence_count,"skills":rows,"confirmed_gaps":None,
            "curriculum_changes_authorized":False,"outcomes_measured":False}

def main():
    import argparse,json,sqlite3
    from collections import Counter
    from pipelines.database.connection import DATABASE
    from pipelines.database.validate import validate
    p=argparse.ArgumentParser()
    p.add_argument("--programme",default="TS_GTL")
    p.add_argument("--city")
    p.add_argument("--all-experience",action="store_true")
    p.add_argument("--since")
    p.add_argument("--until")
    a=p.parse_args()
    db=sqlite3.connect(DATABASE.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA query_only=ON")
        validate(db)
        db.execute("BEGIN")
        r=compare(db,a.programme,a.city,not a.all_experience,a.since,a.until)
        rows=r.pop("skills")
        r["status_counts"]=dict(Counter(x["status"] for x in rows))
        print(json.dumps(r,ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
