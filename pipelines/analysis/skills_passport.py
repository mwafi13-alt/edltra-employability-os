"""Synthetic-only competency portfolio prototype."""
import re
from pipelines.analysis.programme_registry import require_programme

def profile(db,programme,subject,observations):
    require_programme(programme)
    if not isinstance(subject,str) or not re.fullmatch(r"DEMO-[0-9]{1,8}",subject):
        raise ValueError("Synthetic subject required")
    if not isinstance(observations,list):
        raise ValueError("Expected observations")
    known=dict(db.execute("SELECT code,label FROM skills"))
    grouped={}
    seen=set()
    for row in observations:
        if not isinstance(row,dict) or set(row)!={"skill","level","source","artifact_ref","status","review_ref"}:
            raise ValueError("Invalid observation")
        skill=row["skill"]
        level=row["level"]
        if skill not in known or type(level) is not int or not 1<=level<=4:
            raise ValueError("Invalid skill or level")
        if row["source"] not in ("classroom","mission","internship"):
            raise ValueError("Invalid source")
        if row["status"] not in ("pending","validated","rejected"):
            raise ValueError("Invalid status")
        ref=row["artifact_ref"]
        if not isinstance(ref,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",ref):
            raise ValueError("Synthetic artifact reference required")
        review=row["review_ref"]
        if row["status"]=="pending":
            if review is not None:
                raise ValueError("Pending review must be empty")
        elif not isinstance(review,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",review):
            raise ValueError("Synthetic review reference required")
        key=(skill,level,ref)
        if key in seen:
            raise ValueError("Duplicate evidence")
        seen.add(key)
        grouped.setdefault(skill,[]).append(dict(row))
    rows=[]
    for skill,label in sorted(known.items()):
        history=grouped.get(skill,[])
        levels={r["level"] for r in history if r["status"]=="validated"}
        achieved=0
        while achieved<4 and achieved+1 in levels:
            achieved+=1
        rows.append({"skill":skill,"label":label,"simulated_level":achieved,"history":history,
                     "pending_count":sum(r["status"]=="pending" for r in history)})
    return {"programme":programme,"subject":subject,"synthetic":True,"skills":rows,
            "certified":False,"credential_issued":False,"employment_prediction":False}

def portfolio_export(result):
    if result.get("synthetic") is not True or result.get("certified") is not False:
        raise ValueError("Synthetic profile required")
    return {"format":"edltra-demo-portfolio-v1","profile":result,
            "external_transfer":False,"credential_issued":False}

def learning_summary(profiles):
    if not isinstance(profiles,list):
        raise ValueError("Expected profiles")
    counts={}
    subjects=set()
    for p in profiles:
        if p.get("synthetic") is not True or p.get("certified") is not False:
            raise ValueError("Synthetic profile required")
        key=(p["programme"],p["subject"])
        if key in subjects:
            raise ValueError("Duplicate subject")
        subjects.add(key)
        for r in p["skills"]:
            k=(p["programme"],r["skill"])
            levels=counts.setdefault(k,[0]*5)
            levels[r["simulated_level"]]+=1
    return {"synthetic":True,"distribution":[{"programme":p,"skill":s,"counts_by_level":v}
            for (p,s),v in sorted(counts.items())],"decision_status":"not_decided","lesson":None}
