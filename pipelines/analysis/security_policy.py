"""Synthetic authorization policy, not an authentication boundary."""
from dataclasses import dataclass
import re
ROLES={
 "direction": {"decision.approve","report.read"},
 "pedagogy": {"decision.propose","curriculum.propose","report.read"},
 "trainer": {"evidence.submit"},
 "assessor": {"evidence.review"},
 "analyst": {"evidence.submit","report.read"},
 "quality": {"outcome.review","lesson.review","report.read"},
 "career": {"career.read","career.propose"},
 "relations": {"employer.review"},
 "auditor": {"audit.read"},
 "technical_admin": {"system.maintain"},
}
CLASSES={"PUBLIC","INTERNAL","CONFIDENTIAL","PERSONAL","RESTRICTED"}
@dataclass(frozen=True)
class DemoPrincipal:
    ref: str
    roles: frozenset
    programmes: frozenset

def authorize(principal,action,programme,classification,author_ref=None):
    if not isinstance(principal,DemoPrincipal):
        return False
    if not isinstance(principal.ref,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",principal.ref):
        return False
    if not isinstance(principal.roles,frozenset) or not principal.roles or not principal.roles <= ROLES.keys():
        return False
    if not isinstance(principal.programmes,frozenset) or not isinstance(programme,str) or programme not in principal.programmes:
        return False
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,39}",programme):
        return False
    if not isinstance(classification,str) or classification not in {"PUBLIC","INTERNAL"}:
        return False
    if not isinstance(action,str) or not any(action in ROLES[r] for r in principal.roles):
        return False
    if action.endswith((".review",".approve")):
        if not isinstance(author_ref,str) or not re.fullmatch(r"DEMO-[A-Z0-9_-]{1,80}",author_ref) or author_ref==principal.ref:
            return False
    return True

def readiness():
    return {"synthetic_policy_only":True,"authentication_integrated":False,
            "enforcement_integrated":False,"source_governance_unified":False,
            "privacy_review_completed":False,"real_data_authorized":False,
            "production_authorized":False}
