"""Persistent synthetic workflow rehearsal; operational data remains prohibited."""
import argparse,json,sqlite3,tempfile
from pathlib import Path
from datetime import date
from pipelines.database.connection import connect,ROOT
from pipelines.database.market_migration import rehearse,validate_v2
from pipelines.collection.source_qualification import registry
from pipelines.collection.source_gateway import check
from pipelines.collection.controlled_ingestion import ingest
from pipelines.analysis.security_policy import DemoPrincipal
from pipelines.collection.manual_import import register_source
from pipelines.collection.research_center import review_job
from pipelines.extraction.job_competencies import rule_candidates,store_candidates,review
from pipelines.analysis.demand_analytics import report
from pipelines.analysis.curriculum_gap import compare

def eligible(db):
    return [jid for jid,sid,url,source in db.execute(
        "SELECT j.id,j.source_id,j.original_url,p.source_id FROM job_ads j LEFT JOIN ingestion_provenance p ON p.job_id=j.id")
        if check(db,db,sid,source,url,"job_research")]

def guarded_reports(db):
    validate_v2(db)
    # Use an isolated snapshot, never modify the original evidence.
    copy=connect(":memory:")
    try:
        db.backup(copy)
        allowed=set(eligible(copy))
        with copy:
            for (jid,) in copy.execute("SELECT id FROM job_ads").fetchall():
                if jid not in allowed:
                    copy.execute("UPDATE job_ads SET validation_status='rejected' WHERE id=?",(jid,))
        return {"market":report(copy),"gap":compare(copy,entry_level=False)}
    finally:
        copy.close()

def rehearsal():
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"research-demo.sqlite3"
        db=connect(":memory:")
        try:
            db.executescript((ROOT/"config/schema.sql").read_text())
            rehearse(db)
            source=next(k for k,v in registry().items() if v["type"]=="jobs")
            url=registry()[source]["url"]
            sid=register_source(db,"DEMO-source",url)
            today=date.today().isoformat()
            record=dict(source_id=source,method="manual",decision="approved",reviewer="DEMO-R",permission_reference="DEMO-P",license="synthetic",scope="job_research",reviewed_on=today,expires_on=today)
            with db:
                db.execute("UPDATE sources SET collection_allowed=1,terms_reviewed_at=?",(today,))
                db.execute("INSERT INTO permission VALUES (?,'manual',?)",(source,json.dumps(record)))
                db.execute("INSERT INTO skills(code,label,category) VALUES ('DIG-001','Excel','digital')")
            actor=DemoPrincipal("DEMO-A",frozenset({"analyst"}),frozenset({"TS_GTL"}))
            jid=ingest(db,actor,sid,source,url,"DEMO-title","DEMO-description Excel")
            review_job(db,jid,"validated","DEMO-R","Synthetic review")
            store_candidates(db,jid,rule_candidates(db,jid),"rule")
            cid=db.execute("SELECT id FROM job_skills").fetchone()[0]
            review(db,cid,"validated","DEMO-R","Synthetic review")
            disk=connect(path)
            try: db.backup(disk)
            finally: disk.close()
        finally: db.close()
        disk=connect(path)
        try:
            before=guarded_reports(disk)
            with disk: disk.execute("DELETE FROM permission")
            after=guarded_reports(disk)
            assert before["market"]["selected_ads"]==1
            assert before["market"]["ads_with_validated_skill_evidence"]==1
            assert after["market"]["selected_ads"]==0
            assert disk.execute("SELECT count(*) FROM job_ads").fetchone()[0]==1
            return {"synthetic":True,"before":before["market"],"after":after["market"],"gap":before["gap"],"operational_authorized":False}
        finally: disk.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["rehearse"])
    p.parse_args()
    print(json.dumps(rehearsal(),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
