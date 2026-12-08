"""Rule-first proposals, with exact context spans and mandatory human review."""
import re
from pipelines.extraction.skill_normalization import mentions
from pipelines.extraction.hybrid_context import NEG,PREFERRED,REQUIRED,SUSPICIOUS,BACKGROUND

NEG_V3=NEG+r"|\b(?:no|neither|nor|sans|jamais)\b|ليس|ليست"
REQ_V3=REQUIRED+r"|\b(?:indispensable\w*|essential|must)\b|ضروري"
PREF_V3=PREFERRED+r"|\b(?:atout|asset|advantage|optional)\b|ميزة"
BOUNDARY=re.compile(r"[.;!?\n؛؟]|\s+(?:et|and|و)\s+",re.I)

def propose(original,catalogue):
    rows=mentions(original,catalogue)
    boundaries=list(BOUNDARY.finditer(original))
    for row in rows:
        start,end=row["start"],row["end"]
        left=max([m.end() for m in boundaries if m.end()<=start]+[0])
        right=min([m.start() for m in boundaries if m.start()>=end]+[len(original)])
        context=original[left:right]
        sentence_left=max(original.rfind(c,0,start) for c in ".;!?\n؛؟")+1
        sentence_right=min([p for c in ".;!?\n؛؟" if (p:=original.find(c,end))>=0]+[len(original)])
        sentence=original[sentence_left:sentence_right]
        if re.fullmatch(r"\s*"+re.escape(row["evidence_text"])+r"\s*",context,re.I):
            others=[x for x in rows if end<x["start"]<sentence_right]
            if len(others)==1 and re.fullmatch(r"\s+(?:et|and|و)\s+",original[end:others[0]["start"]],re.I):
                suffix=original[others[0]["end"]:sentence_right].strip()
                if re.fullmatch(r"(?:"+REQ_V3+"|"+PREF_V3+")",suffix,re.I):
                    right=sentence_right
                    context=original[left:right]
        req=bool(re.search(REQ_V3,context,re.I))
        pref=bool(re.search(PREF_V3,context,re.I))
        reasons=[]
        for pattern,reason in ((NEG_V3,"negation"),(SUSPICIOUS,"suspicious_context"),(BACKGROUND,"background")):
            if re.search(pattern,context,re.I):
                reasons.append(reason)
        if re.search(SUSPICIOUS,sentence,re.I) and "suspicious_context" not in reasons:
            reasons.append("suspicious_context")
        if req==pref:
            reasons.append("ambiguous_or_missing_level")
        row.update(context=context,context_start=left,context_end=right,
                   suggested_level=None if reasons else ("required" if req else "preferred"),
                   review_reasons=reasons,status="human_review_required")
    return rows
