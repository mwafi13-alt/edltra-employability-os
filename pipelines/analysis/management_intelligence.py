"""Read-only synthetic management report, not an operational dashboard."""
from pipelines.analysis import career_center as c, corporate_training as t, opportunity_management as o, cbe, graduate_outcomes as g, mission_workflow as w
from pipelines.analysis.programme_registry import require_programme
import json

def report(db,hr,skills,programme,students,cohort,members,observations,runs):
    require_programme(programme)
    for conn in (db,hr,skills): c.guard(conn)
    if not isinstance(students,list) or len(set(students))!=len(students):
        raise ValueError("Unique student roster required")
    if not isinstance(runs,list) or len(set(runs))!=len(runs):
        raise ValueError("Unique run roster required")
    for s in students: c.ref(s)
    missions=[]
    for run in runs:
        c.ref(run)
        row=skills.execute("SELECT missions FROM ve_run WHERE ref=?",(run,)).fetchone()
        if not row or any(m["programme"]!=programme for m in json.loads(row[0])):
            raise ValueError("Run outside programme")
        missions.append(w.report(skills,run))
    outcomes=g.report(programme,cohort,members,observations)
    training=t.report(db,hr,programme)
    offers=o.report(db,hr,programme)["offers"]
    return {"programme":programme,"synthetic":True,
        "internships":c.report(db,programme)["counts"],
        "opportunities":{"eligible_offers":sum(x["eligible"] for x in offers),
                         "available_capacity":sum(x["available"] for x in offers)},
        "training_needs":[{"subject_ref":x["subject_ref"],"distinct_companies":x["distinct_companies"]} for x in training["needs"]],
        "competencies":cbe.analytics(skills,programme,students),
        "missions":{"delivered":sum(x["delivered"] for x in missions),"total":sum(x["total"] for x in missions)},
        "graduate_checkpoints":outcomes["checkpoints"],
        "market_intelligence":None,"market_status":"not_connected",
        "confirmed_placements":None,"paid_enrolments":None,
        "decision_status":"not_decided","lesson":None,
        "operational_authorized":False,"publication_authorized":False}
