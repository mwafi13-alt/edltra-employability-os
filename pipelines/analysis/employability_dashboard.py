"""Read-only evidence coverage dashboard; absence of evidence is not a gap."""
import json
from pipelines.database.connection import connect
from pipelines.database.validate import validate

def dashboard(db):
    jobs=db.execute("""SELECT count(*) FROM job_ads j JOIN sources s ON s.id=j.source_id
        WHERE j.validation_status='validated' AND s.collection_allowed=1""").fetchone()[0]
    sequences=db.execute("""SELECT count(*) FROM curriculum_sequences q JOIN curriculum_units u ON u.id=q.unit_id WHERE u.programme_code='TS_GTL'""").fetchone()[0]
    rows=[]
    for sid,code,label in db.execute("SELECT id,code,label FROM skills ORDER BY code"):
        demand=db.execute("""SELECT count(DISTINCT j.id) FROM job_skills k JOIN job_ads j ON j.id=k.job_id JOIN sources s ON s.id=j.source_id WHERE k.skill_id=? AND k.validation_status='validated' AND j.validation_status='validated' AND s.collection_allowed=1""",(sid,)).fetchone()[0]
        coverage=db.execute("""SELECT count(*) FROM curriculum_skills k JOIN curriculum_sequences q ON q.id=k.sequence_id JOIN curriculum_units u ON u.id=q.unit_id WHERE k.skill_id=? AND k.validation_status='validated' AND u.programme_code='TS_GTL'""",(sid,)).fetchone()[0]
        status="insufficient_evidence" if not jobs or not sequences else ("documented_overlap" if demand and coverage else "review_needed" if demand else "no_observed_demand")
        rows.append({"code":code,"label":label,"validated_job_mentions":demand,"validated_sequence_links":coverage,"status":status})
    return {"programme":"TS_GTL","validated_jobs":jobs,"research_target":200,"curriculum_sequences":sequences,"status":"awaiting_evidence" if not jobs or not sequences else "exploratory_only","confirmed_gaps":None,"skills":rows}

def main():
    db=connect()
    try:
        db.execute("PRAGMA query_only=ON")
        validate(db)
        print(json.dumps(dashboard(db),ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
