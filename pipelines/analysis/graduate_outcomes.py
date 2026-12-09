"""Synthetic longitudinal outcomes; no inference of causal impact."""
from pipelines.analysis import graduate_tracking as g

def report(programme,cohort,members,observations):
    checkpoints=[g.report(programme,cohort,members,observations,m) for m in (3,6,12)]
    known={(r["subject"],r["month"]):r["status"] for r in observations
           if r["review_status"]=="validated" and r["status"]!="unknown"}
    transitions=[]
    for a,b in ((3,6),(6,12)):
        counts={}
        for s in members:
            key=(known.get((s,a),"unknown"),known.get((s,b),"unknown"))
            counts[key]=counts.get(key,0)+1
        transitions.append({"from_month":a,"to_month":b,"counts":[
            {"from":x,"to":y,"count":n} for (x,y),n in sorted(counts.items())]})
    return {"programme":programme,"cohort":cohort,"synthetic":True,
            "checkpoints":checkpoints,"transitions":transitions,
            "followup":[{"month":m,"subjects":[s for s in members if (s,m) not in known]} for m in (3,6,12)],
            "decision_status":"not_decided","causal_impact":None,
            "publication_authorized":False,"operational_authorized":False}
