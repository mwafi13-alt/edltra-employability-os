"""Synthetic-only advisory comparison; no hiring decisions or candidate ranking."""
import re
from pipelines.analysis.skills_passport import profile

def compare(db,programme,subject,observations,requirements):
    passport=profile(db,programme,subject,observations)
    skills={r["skill"]:r for r in passport["skills"]}
    if not isinstance(requirements,list):
        raise ValueError("Expected requirements")
    seen=set()
    rows=[]
    for r in requirements:
        if not isinstance(r,dict) or set(r)!={"skill","target_level","priority","evidence_ref"}:
            raise ValueError("Invalid requirement")
        code=r["skill"]
        if code not in skills or code in seen:
            raise ValueError("Unknown or duplicate skill")
        seen.add(code)
        target=r["target_level"]
        if target is not None and (type(target) is not int or not 1<=target<=4):
            raise ValueError("Invalid target")
        if r["priority"] not in ("required","preferred","unknown"):
            raise ValueError("Invalid priority")
        ref=r["evidence_ref"]
        if not isinstance(ref,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",ref):
            raise ValueError("Synthetic requirement reference required")
        skill=skills[code]
        level=skill["simulated_level"]
        if target is None or r["priority"]=="unknown":
            status="requirement_unknown"
        elif level==0:
            status="not_assessed"
        elif level>=target:
            status="documented_match"
        else:
            status="development_needed"
        action={"requirement_unknown":"clarify_requirement","not_assessed":"propose_practical_assessment",
                "documented_match":"retain_evidence","development_needed":"propose_practice"}[status]
        rows.append({**r,"simulated_level":level,"status":status,"proposed_action":action,
                     "evidence_history":skill["history"]})
    counts={k:sum(r["status"]==k for r in rows) for k in
            ("documented_match","development_needed","not_assessed","requirement_unknown")}
    return {"programme":programme,"synthetic":True,"requirements":rows,"counts":counts,
            "status":"descriptive_only" if rows else "insufficient_evidence",
            "decision_status":"not_decided","employment_prediction":None,
            "candidate_ranking":False,"automatic_rejection":False}

def development_plan(result):
    if result.get("synthetic") is not True or result.get("decision_status")!="not_decided":
        raise ValueError("Synthetic undecided comparison required")
    return {"synthetic":True,"decision_status":"not_decided","actions":[
        {"skill":r["skill"],"priority":r["priority"],"action":r["proposed_action"],
         "target_level":r["target_level"],"evidence_ref":r["evidence_ref"]}
        for r in result["requirements"] if r["status"]!="documented_match"],
        "outcome":None,"lesson":None}
