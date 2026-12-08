"""Draft simulation missions and evidence-to-learning workflow; no personal data."""
import re
from pipelines.analysis.programme_registry import require_programme

DEPARTMENTS=("supply_chain","customs","international_trade","business_intelligence","marketing","it")
TOOLS=("ILIAS","ERPNext","Nextcloud","Office","PlugNMeet","JupyterHub","Mahara")
def nonblank(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Nonempty text required")
    return value.strip()

def validate_mission(db,m):
    keys={"code","programme","year","department","role","title","scenario","hours","deliverables","rubric","tools","status"}
    if not isinstance(m,dict) or set(m)!=keys or m["status"]!="draft":
        raise ValueError("Draft mission required")
    if not re.fullmatch(r"[A-Z][A-Z0-9_-]{1,39}",nonblank(m["code"])):
        raise ValueError("Invalid code")
    require_programme(m["programme"])
    if type(m["year"]) is not int or m["year"] not in (1,2) or type(m["hours"]) is not int or m["hours"]<=0:
        raise ValueError("Invalid year or hours")
    if m["department"] not in DEPARTMENTS:
        raise ValueError("Unknown department")
    for key in ("role","title","scenario"):
        nonblank(m[key])
    for key in ("deliverables","tools","rubric"):
        if not isinstance(m[key],list) or not m[key]:
            raise ValueError("Nonempty list required")
    deliverables=[nonblank(x) for x in m["deliverables"]]
    if len(set(deliverables))!=len(deliverables) or any(t not in TOOLS for t in m["tools"]):
        raise ValueError("Invalid deliverables or tools")
    known={r[0] for r in db.execute("SELECT code FROM skills")}
    seen=set()
    for r in m["rubric"]:
        if not isinstance(r,dict) or set(r)!={"skill","deliverable","criterion","target_level"}:
            raise ValueError("Invalid rubric")
        if r["skill"] not in known or r["skill"] in seen or r["deliverable"] not in deliverables:
            raise ValueError("Invalid skill or deliverable")
        seen.add(r["skill"])
        nonblank(r["criterion"])
        if type(r["target_level"]) is not int or not 1<=r["target_level"]<=4:
            raise ValueError("Invalid target level")
    return {"mission":m,"simulation":True,"market_validated":False,"curriculum_change_authorized":False}

def review_artifacts(db,mission,observations):
    validate_mission(db,mission)
    if not isinstance(observations,list):
        raise ValueError("Expected observations")
    rubric={r["skill"]:r for r in mission["rubric"]}
    seen=set()
    results=[]
    for row in observations:
        if not isinstance(row,dict) or set(row)!={"skill","artifact_ref","observation","proposed_level"}:
            raise ValueError("Invalid observation")
        skill=row["skill"]
        if skill not in rubric or skill in seen:
            raise ValueError("Unknown or duplicate skill")
        seen.add(skill)
        nonblank(row["artifact_ref"])
        nonblank(row["observation"])
        if type(row["proposed_level"]) is not int or not 0<=row["proposed_level"]<=4:
            raise ValueError("Invalid proposed level")
        results.append({**row,"status":"pending_human_review","certified":False})
    return results

def learning_proposal(mission_code,evidence_refs,decision_rationale,metric):
    nonblank(mission_code)
    if not isinstance(evidence_refs,list) or not evidence_refs:
        raise ValueError("Evidence references required")
    for ref in evidence_refs:
        nonblank(ref)
    return {"mission_code":mission_code,"evidence_refs":list(evidence_refs),
            "decision_rationale":nonblank(decision_rationale),"outcome_metric":nonblank(metric),
            "decision_status":"not_decided","outcome":None,"lesson":None}

def collaboration(db,missions,handoffs):
    if not isinstance(missions,list) or len(missions)<2 or not isinstance(handoffs,list) or not handoffs:
        raise ValueError("Multiple missions and handoffs required")
    by_code={}
    for m in missions:
        validate_mission(db,m)
        if m["code"] in by_code:
            raise ValueError("Duplicate mission")
        by_code[m["code"]]=m
    for h in handoffs:
        if not isinstance(h,dict) or set(h)!={"from","to","deliverable"}:
            raise ValueError("Invalid handoff")
        if h["from"] not in by_code or h["to"] not in by_code or h["from"]==h["to"]:
            raise ValueError("Invalid endpoints")
        if h["deliverable"] not in by_code[h["from"]]["deliverables"]:
            raise ValueError("Unknown deliverable")
    return {"status":"draft","handoffs":handoffs,"integration_executed":False}
