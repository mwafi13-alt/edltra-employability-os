"""Synthetic cohort snapshots; adapted metrics, not NACE/WIOA compliance."""
import re
from pipelines.analysis.programme_registry import require_programme
STATUSES=("employed","self_employed","further_education","seeking_employment","seeking_education","not_seeking","unknown")
def rate(n,d):
    return {"numerator":n,"denominator":d,"value":n/d if d else None}

def report(programme,cohort,members,observations,month):
    require_programme(programme)
    if not isinstance(cohort,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,40}",cohort):
        raise ValueError("Synthetic cohort required")
    if type(month) is not int or month not in (3,6,12):
        raise ValueError("Invalid checkpoint")
    if not isinstance(members,list) or any(not isinstance(m,str) or not re.fullmatch(r"DEMO-[0-9]{1,8}",m) for m in members):
        raise ValueError("Synthetic members required")
    if len(set(members))!=len(members):
        raise ValueError("Duplicate member")
    if not isinstance(observations,list):
        raise ValueError("Expected observations")
    member_set=set(members)
    seen=set()
    counts=dict.fromkeys(STATUSES,0)
    for r in observations:
        if not isinstance(r,dict) or set(r)!={"subject","month","status","review_status","evidence_ref"}:
            raise ValueError("Invalid observation")
        if r["subject"] not in member_set or type(r["month"]) is not int or r["month"] not in (3,6,12):
            raise ValueError("Invalid member or checkpoint")
        key=(r["subject"],r["month"])
        if key in seen:
            raise ValueError("Conflicting or duplicate snapshot")
        seen.add(key)
        if r["status"] not in STATUSES or r["review_status"] not in ("pending","validated","rejected"):
            raise ValueError("Invalid status")
        if not isinstance(r["evidence_ref"],str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",r["evidence_ref"]):
            raise ValueError("Synthetic reference required")
        if r["month"]==month and r["review_status"]=="validated" and r["status"]!="unknown":
            counts[r["status"]]+=1
    total=len(members)
    known=sum(counts.values())
    counts["unknown"]=total-known
    employed=counts["employed"]+counts["self_employed"]
    positive=employed+counts["further_education"]
    return {"programme":programme,"cohort":cohort,"month":month,"synthetic":True,"counts":counts,
            "knowledge_rate":rate(known,total),"documented_employment":rate(employed,total),
            "employment_among_known":rate(employed,known),
            "adapted_career_outcomes":rate(positive,known-counts["not_seeking"]),
            "knowledge_target_met":known/total>=0.65 if total else None,
            "employment_upper_bound":rate(employed+counts["unknown"],total),
            "causal_impact":None,"publication_authorized":False,"decision_status":"not_decided"}
