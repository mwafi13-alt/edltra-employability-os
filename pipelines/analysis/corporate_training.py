"""Synthetic training needs, not sales forecasts or confirmed orders."""
import json
from pipelines.analysis import career_center as career
from pipelines.analysis.programme_registry import require_programme

def report(db,hr,programme):
    career.guard(db)
    career.guard(hr)
    require_programme(programme)
    groups={}
    excluded=0
    for fid,payload,status in hr.execute("SELECT id,payload,status FROM feedback ORDER BY id"):
        record=json.loads(payload)
        if record["programme"]!=programme or record["kind"]!="continuing_education":
            continue
        if status!="validated":
            excluded+=1
            continue
        for key in ("company_ref","subject_ref","evidence_ref","permission_ref"):
            career.ref(record[key])
        companies=db.execute("SELECT id FROM company WHERE name=? AND status='validated'",(record["company_ref"],)).fetchall()
        if len(companies)!=1:
            excluded+=1
            continue
        group=groups.setdefault(record["subject_ref"],{"companies":set(),"feedback":[]})
        group["companies"].add(companies[0][0])
        group["feedback"].append({"id":fid,"evidence_ref":record["evidence_ref"],"statement":record["statement"]})
    return {"programme":programme,"synthetic":True,"excluded":excluded,
            "needs":[{"subject_ref":key,"distinct_companies":len(g["companies"]),
                      "feedback":g["feedback"],"action":"clarify_audience_scope_budget_schedule",
                      "decision_status":"not_decided"} for key,g in sorted(groups.items())],
            "confirmed_orders":None,"paid_enrolments":None,"revenue_forecast":None,
            "operational_authorized":False}
