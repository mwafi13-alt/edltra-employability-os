"""Draft evidence-based assessment rules; no student records or persistence."""
from pipelines.analysis.competency_taxonomy import load_taxonomy, validate_taxonomy

def assess(code, evidence_by_level):
    """Return highest consecutive level with explicit human-approved evidence.
    Evidence references are opaque local identifiers, not personal information.
    """
    taxonomy = load_taxonomy()
    validate_taxonomy(taxonomy)
    if code not in {s["code"] for s in taxonomy["skills"]}:
        raise ValueError("Unknown competency")
    if not isinstance(evidence_by_level, dict):
        raise ValueError("Expected evidence mapping")
    for level, evidence in evidence_by_level.items():
        if type(level) is not int or level not in range(1,5):
            raise ValueError("Invalid level")
        if not isinstance(evidence,dict) or type(evidence.get("approved")) is not bool:
            raise ValueError("Explicit review decision required")
        ref = evidence.get("reference")
        if not isinstance(ref,str) or not ref.strip():
            raise ValueError("Evidence reference required")
    achieved = 0
    for level in range(1,5):
        if not evidence_by_level.get(level,{}).get("approved",False):
            break
        achieved = level
    return {"code":code,"level":achieved,"status":"draft_assessment",
            "employment_prediction":False}
