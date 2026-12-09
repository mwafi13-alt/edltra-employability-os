"""Synthetic development plan with before/after competency evidence."""
from pipelines.analysis import career_matching as matching, career_center as career

def assess(skills,programme,student,goal,observations,requirements):
    career.guard(skills)
    career.ref(student)
    career.ref(goal)
    comparison=matching.compare(skills,programme,student,observations,requirements)
    return {"student":student,"goal":goal,"programme":programme,
            "comparison":comparison,"plan":matching.development_plan(comparison),
            "synthetic":True,"operational_authorized":False}

def evaluate(skills,programme,student,goal,before,after,requirements):
    baseline=assess(skills,programme,student,goal,before,requirements)
    followup=assess(skills,programme,student,goal,after,requirements)
    rows=[]
    for old,new in zip(baseline["comparison"]["requirements"],followup["comparison"]["requirements"]):
        rows.append({"skill":old["skill"],"baseline":old["simulated_level"],
                     "followup":new["simulated_level"],"target":old["target_level"],
                     "change":new["simulated_level"]-old["simulated_level"],
                     "status":new["status"]})
    return {"baseline":baseline,"followup":followup,"progress":rows,
            "causal_effect":None,"employment_prediction":None,
            "lesson_review_required":True,"operational_authorized":False}
