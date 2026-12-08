"""Validate a draft taxonomy offline; never infer employer demand."""
import json
import re
from pipelines.database.connection import ROOT

PREFIXES = {"technical":"TEC","digital":"DIG","language":"LNG",
            "soft_skill":"SFT","regulatory":"REG","management":"MGT"}

def validate_taxonomy(data):
    if data.get("status") != "draft" or data.get("programme") != "TS_GTL":
        raise ValueError("Expected draft TS_GTL taxonomy")
    if not isinstance(data.get("provenance"),str) or not data["provenance"].strip():
        raise ValueError("Provenance required")
    skills = data["skills"]
    if not isinstance(skills,list) or not skills:
        raise ValueError("Skills required")
    codes, labels, counts = set(), set(), {}
    for skill in skills:
        code, label, category = skill["code"], skill["label"], skill["category"]
        if category not in PREFIXES or not re.fullmatch(PREFIXES[category]+r"-[0-9]{3}",code):
            raise ValueError("Invalid category or code")
        if not isinstance(label,str) or not label.strip():
            raise ValueError("Missing label")
        normalized = " ".join(label.casefold().split())
        if code in codes or normalized in labels:
            raise ValueError("Duplicate competency")
        codes.add(code)
        labels.add(normalized)
        counts[category] = counts.get(category,0)+1
    if set(counts) != set(PREFIXES):
        raise ValueError("All six categories required")
    return {"status":"draft","skills":len(skills),"categories":counts,
            "employer_validated":False}

def load_taxonomy():
    return json.loads((ROOT/"config/competency_taxonomy.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(validate_taxonomy(load_taxonomy()),ensure_ascii=False,indent=2))
