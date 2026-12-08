"""Read-only, programme-scoped graph projection of validated evidence."""
from pipelines.analysis.programme_registry import require_programme

def build(db,programme="TS_GTL"):
    require_programme(programme)
    nodes={}
    edges=[]
    def node(kind,key,label,**attrs):
        identifier=f"{kind}:{key}"
        nodes[identifier]={"id":identifier,"kind":kind,"label":label,**attrs}
        return identifier
    def edge(source,target,kind,**attrs):
        edges.append({"source":source,"target":target,"kind":kind,**attrs})
    p=node("programme",programme,programme)
    skills={}
    for sid,code,label,category in db.execute("SELECT id,code,label,category FROM skills ORDER BY code"):
        skills[sid]=node("skill",code,label,category=category,taxonomy_status="not_independently_verified")
    for uid,year,code,title in db.execute("SELECT id,academic_year,unit_code,title FROM curriculum_units WHERE programme_code=? ORDER BY id",(programme,)):
        u=node("unit",uid,title,code=code,year=year)
        edge(p,u,"contains")
        for seq,sc,st,hours in db.execute("SELECT id,sequence_code,title,official_hours FROM curriculum_sequences WHERE unit_id=? ORDER BY id",(uid,)):
            s=node("sequence",seq,st,code=sc,hours=hours)
            edge(u,s,"contains")
            for sid,evidence in db.execute("SELECT skill_id,evidence_text FROM curriculum_skills WHERE sequence_id=? AND validation_status='validated' ORDER BY skill_id",(seq,)):
                edge(s,skills[sid],"teaches",evidence=evidence)
    # Market evidence is shared, not attributed to the selected programme.
    for jid,title,sid,evidence,level in db.execute("""SELECT j.id,j.title,k.skill_id,k.evidence_text,k.requirement_level
        FROM job_skills k JOIN job_ads j ON j.id=k.job_id JOIN sources src ON src.id=j.source_id
        WHERE k.validation_status='validated' AND j.validation_status='validated' AND src.collection_allowed=1
        ORDER BY j.id,k.id"""):
        j=node("job",jid,title,scope="unfiltered_market")
        edge(j,skills[sid],"observed_requirement",evidence=evidence,level=level)
    return {"programme":programme,"nodes":list(nodes.values()),"edges":edges,
            "market_scope":"unfiltered_validated_jobs","confirmed_gaps":None,
            "employment_prediction":False}

def summary(graph):
    from collections import Counter
    return {"programme":graph["programme"],"nodes":dict(Counter(n["kind"] for n in graph["nodes"])),
            "edges":dict(Counter(e["kind"] for e in graph["edges"])),
            "confirmed_gaps":None,"market_scope":graph["market_scope"]}

def main():
    import argparse,json,sqlite3
    from pipelines.database.connection import DATABASE
    from pipelines.database.validate import validate
    p=argparse.ArgumentParser()
    p.add_argument("--programme",default="TS_GTL")
    args=p.parse_args()
    db=sqlite3.connect(DATABASE.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA query_only=ON")
        validate(db)
        db.execute("BEGIN")
        print(json.dumps(summary(build(db,args.programme)),ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
