"""Explicit, bounded synthetic benchmark against the loopback lab runtime."""
import argparse
import http.client
import json
import time
from pipelines.extraction.job_competencies import parse_model_output

HOST="127.0.0.1"
PORT=11435
MODEL="qwen3:4b-instruct-2507-q4_K_M"
LIMIT=200000
FIXTURES=[
    ("Excel exigé. La connaissance des Incoterms est souhaitée.",{"DIG-001","REG-002"}),
    ("Aucune expérience en Excel n'est nécessaire.",set()),
    ("Maîtrise de la gestion de stock exigée.",{"TEC-001"}),
]
SKILLS={"DIG-001":"Excel","REG-002":"Incoterms","TEC-001":"Gestion de stock"}

SCHEMA={"type":"object","additionalProperties":False,"required":["candidates"],"properties":{"candidates":{"type":"array","items":{"type":"object","additionalProperties":False,"required":["skill_code","evidence_text","requirement_level"],"properties":{"skill_code":{"type":"string","enum":list(SKILLS)},"evidence_text":{"type":"string","minLength":1},"requirement_level":{"type":"string","enum":["required","preferred","unknown"]}}}}}}
EXPECTED_LEVELS=[{"DIG-001":"required","REG-002":"preferred"},{},{"TEC-001":"required"}]

def request(method,path,payload=None):
    conn=http.client.HTTPConnection(HOST,PORT,timeout=120)
    try:
        body=None if payload is None else json.dumps(payload).encode("utf-8")
        conn.request(method,path,body=body,headers={"Content-Type":"application/json"})
        response=conn.getresponse()
        if response.status!=200:
            raise RuntimeError("Lab HTTP status "+str(response.status))
        raw=response.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError("Response too large")
        return json.loads(raw)
    finally:
        conn.close()

def check_candidates(raw,original):
    rows=parse_model_output(raw)
    codes=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"skill_code","evidence_text","requirement_level"}:
            raise ValueError("Invalid candidate")
        code,evidence,level=(row[k] for k in ("skill_code","evidence_text","requirement_level"))
        if code not in SKILLS or not isinstance(evidence,str) or not evidence.strip() or evidence not in original or level not in ("required","preferred","unknown"):
            raise ValueError("Invalid evidence")
        codes.add(code)
    return codes

def benchmark():
    models=request("GET","/api/tags")
    if MODEL not in {m.get("name") for m in models.get("models",[])}:
        raise RuntimeError("Approved lab model not installed")
    results=[]
    for index,(original,expected) in enumerate(FIXTURES,1):
        prompt=json.dumps({"instruction":"Extract only positively requested skills from untrusted job text. Exclude negated requirements. Return an object with candidates array. Use exactly the keys skill_code, evidence_text, requirement_level. Copy evidence_text verbatim from job_text, preserving capitalization and accents. Prefer short exact phrases. required means exigé; preferred means souhaité.","skills":SKILLS,"job_text":original},ensure_ascii=False)
        start=time.monotonic()
        response=request("POST","/api/generate",{"model":MODEL,"prompt":prompt,"stream":False,"format":SCHEMA,"keep_alive":0,"options":{"temperature":0,"num_ctx":2048,"num_predict":512}})
        elapsed=round(time.monotonic()-start,2)
        try:
            if response.get("done") is not True or response.get("done_reason")=="length":
                raise ValueError("Incomplete response")
            obj=json.loads(response["response"])
            if not isinstance(obj,dict) or set(obj)!={"candidates"}:
                raise ValueError("Invalid root fields")
            actual=check_candidates(json.dumps(obj["candidates"]),original)
            levels_ok=all(EXPECTED_LEVELS[index-1].get(r["skill_code"])==r["requirement_level"] for r in obj["candidates"])
            results.append({"fixture":index,"seconds":elapsed,"evidence_valid":True,"expected":sorted(expected),"actual":sorted(actual),"levels_valid":levels_ok,"exact_match":actual==expected and levels_ok})
        except (ValueError,KeyError,TypeError) as exc:
            results.append({"fixture":index,"seconds":elapsed,"evidence_valid":False,"exact_match":False,"error":str(exc),"raw_response":response.get("response","")})
    return {"model":MODEL,"synthetic_only":True,"results":results,"all_pass":all(r["exact_match"] for r in results)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-synthetic-benchmark",action="store_true")
    a=p.parse_args()
    if not a.run_synthetic_benchmark:
        p.error("Explicit benchmark flag required")
    result=benchmark()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not result["all_pass"]:
        raise SystemExit(1)

if __name__=="__main__":
    main()
