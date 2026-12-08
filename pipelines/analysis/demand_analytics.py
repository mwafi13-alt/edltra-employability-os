"""Descriptive counts of validated advertisements, not market estimates."""
from collections import defaultdict
from datetime import date
import unicodedata

def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKD",value or "").casefold() if not unicodedata.combining(c)).strip()

def report(db,city=None,entry_level=False,since=None,until=None):
    if city is not None and (not isinstance(city,str) or not city.strip()):
        raise ValueError("Invalid city")
    if type(entry_level) is not bool:
        raise ValueError("Invalid entry-level flag")
    lo=date.fromisoformat(since) if since else None
    hi=date.fromisoformat(until) if until else None
    if lo and hi and lo>hi:
        raise ValueError("Invalid date interval")
    jobs={}
    for jid,jcity,zone,minimum,maximum,beginner,published in db.execute("""SELECT j.id,j.city,j.zone,j.experience_min_years,j.experience_max_years,j.beginner_accepted,j.published_date
        FROM job_ads j JOIN sources s ON s.id=j.source_id
        WHERE j.validation_status='validated' AND s.collection_allowed=1 ORDER BY j.id"""):
        if city is not None and normalize(city) not in (normalize(jcity),normalize(zone)):
            continue
        if entry_level and not (beginner==1 or (beginner!=0 and maximum is not None and 0<=maximum<=2)):
            continue
        if lo or hi:
            try:
                day=date.fromisoformat(published)
            except (ValueError,TypeError):
                continue
            if (lo and day<lo) or (hi and day>hi):
                continue
        jobs[jid]=jcity
    grouped=defaultdict(lambda:defaultdict(set))
    metadata={}
    covered=set()
    for jid,code,label,category,level in db.execute("""SELECT k.job_id,s.code,s.label,s.category,k.requirement_level
        FROM job_skills k JOIN skills s ON s.id=k.skill_id
        WHERE k.validation_status='validated' ORDER BY s.code,k.job_id"""):
        if jid not in jobs:
            continue
        covered.add(jid)
        grouped[code][jid].add(level)
        metadata[code]=(label,category)
    rows=[]
    for code,observations in grouped.items():
        counts={"required":0,"preferred":0,"unknown":0,"conflicting":0}
        for levels in observations.values():
            explicit=levels-{"unknown"}
            key="conflicting" if len(explicit)>1 else next(iter(explicit),"unknown")
            counts[key]+=1
        label,category=metadata[code]
        rows.append({"skill_code":code,"label":label,"category":category,"observed_ads":len(observations),**counts,
                     "share_of_selected_ads":len(observations)/len(jobs)})
    rows.sort(key=lambda r:(-r["observed_ads"],r["skill_code"]))
    return {"status":"no_selected_ads" if not jobs else "no_validated_skill_evidence" if not covered else "descriptive_only",
            "filters":{"city_or_zone":city,"entry_level":entry_level,"since":since,"until":until},
            "selected_ads":len(jobs),"ads_with_validated_skill_evidence":len(covered),
            "skills":rows,"representative_market_estimate":False,"confirmed_demand":None,"confirmed_gaps":None}

def main():
    import argparse,json,sqlite3
    from pipelines.database.connection import DATABASE
    from pipelines.database.validate import validate
    p=argparse.ArgumentParser()
    p.add_argument("--city")
    p.add_argument("--entry-level",action="store_true")
    p.add_argument("--since")
    p.add_argument("--until")
    a=p.parse_args()
    db=sqlite3.connect(DATABASE.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA query_only=ON")
        validate(db)
        db.execute("BEGIN")
        print(json.dumps(report(db,a.city,a.entry_level,a.since,a.until),ensure_ascii=False,indent=2))
    finally:
        db.close()

if __name__=="__main__":
    main()
