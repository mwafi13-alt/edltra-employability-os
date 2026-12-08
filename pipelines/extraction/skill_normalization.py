"""Draft multilingual aliases; literal mentions are not requirements."""
import re
from pipelines.extraction.job_competencies import job_text,store_candidates

ALIASES={
"TEC-001":("suivi des stocks","gestion des stocks","inventory management","إدارة المخزون"),
"TEC-002":("stocktaking","الجرد"),
"TEC-006":("procurement","التموين"),
"DIG-001":("Excel","إكسل"),
"DIG-002":("ERP",),
"DIG-003":("WMS",),
"DIG-004":("TMS",),
"REG-001":("customs procedures","الإجراءات الجمركية"),
"REG-002":("Incoterms",),
"SFT-003":("travailler en équipe","teamwork","العمل الجماعي"),
"MGT-005":("accounting","المحاسبة"),
"LNG-002":("professional English","اللغة الإنجليزية المهنية"),
}

def mentions(original,catalogue):
    if not isinstance(original,str) or len(original)>200000:
        raise ValueError("Invalid original text")
    result=[]
    for code,label in sorted(catalogue.items()):
        terms=set((label,)+ALIASES.get(code,()))
        spans=set()
        for term in sorted(terms):
            for m in re.finditer(r"(?<!\w)"+re.escape(term)+r"(?!\w)",original,re.IGNORECASE):
                spans.add((m.start(),m.end()))
        for start,end in sorted(spans):
            result.append({"skill_code":code,"evidence_text":original[start:end],"start":start,"end":end,"status":"unreviewed_mention"})
    return result

def inspect_job(db,job_id):
    return mentions(job_text(db,job_id),dict(db.execute("SELECT code,label FROM skills")))

def stage_reviewed_mentions(db,job_id,rows):
    """Explicit operator selection; still pending, never automatically validated."""
    if not isinstance(rows,list) or len(rows)>500:
        raise ValueError("Invalid selection")
    original=job_text(db,job_id)
    known={(r["skill_code"],r["start"],r["end"]) for r in inspect_job(db,job_id)}
    candidates=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"skill_code","start","end","requirement_level"}:
            raise ValueError("Invalid selection fields")
        code,start,end,level=(row[k] for k in ("skill_code","start","end","requirement_level"))
        if not isinstance(code,str) or type(start) is not int or type(end) is not int or (code,start,end) not in known or level not in ("required","preferred"):
            raise ValueError("Unknown mention or invalid level")
        candidates.append({"skill_code":code,"evidence_text":original[start:end],"requirement_level":level})
    return store_candidates(db,job_id,candidates,"manual")
