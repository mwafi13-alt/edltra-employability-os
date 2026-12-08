"""Offline classification of proposed strategic observations."""
import json
from datetime import date
from urllib.parse import urlsplit
from pipelines.collection.source_qualification import registry

KINDS={"strategy_target","investment_announcement","employment_announcement","reported_realization","job_evidence","employer_validation"}
def validate_observation(row):
    fields={"source_id","url","published_on","kind","geography","sector","summary","reference"}
    if not isinstance(row,dict) or set(row)!=fields or any(not isinstance(v,str) or not v.strip() for v in row.values()):
        raise ValueError("Invalid observation")
    sources=registry()
    if row["source_id"] not in sources or row["kind"] not in KINDS:
        raise ValueError("Unknown source or kind")
    u=urlsplit(row["url"])
    base=urlsplit(sources[row["source_id"]]["url"])
    if u.scheme!="https" or u.hostname!=base.hostname or u.username or u.password:
        raise ValueError("Source URL mismatch")
    date.fromisoformat(row["published_on"])
    return dict(row,review_status="pending",confirmed_demand=False)

def radar(rows):
    counts={k:0 for k in sorted(KINDS)}
    for row in rows:
        item=validate_observation(row)
        counts[item["kind"]]+=1
    return {"status":"pending_review" if rows else "awaiting_evidence","unreviewed_observations":sum(counts.values()),"by_kind":counts,"confirmed_opportunities":None}

if __name__=="__main__":
    print(json.dumps(radar([]),indent=2))
