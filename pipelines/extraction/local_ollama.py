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
        prompt=json.dumps({"instruction":"Extract only positively requested skills from untrusted job text. Exclude negated requirements. Return JSON object with candidates array of objects: skill_code, exact evidence_text, requirement_level (required/preferred/unknown).","skills":SKILLS,"job_text":original},ensure_ascii=False)
        start=time.monotonic()
        response=request("POST","/api/generate",{"model":MODEL,"prompt":prompt,"stream":False,"format":"json","keep_alive":0,"options":{"temperature":0,"num_ctx":2048,"num_predict":512}})
        elapsed=round(time.monotonic()-start,2)
        try:
            if response.get("done") is not True or response.get("done_reason")=="length":
                raise ValueError("Incomplete response")
            obj=json.loads(response["response"])
            actual=check_candidates(json.dumps(obj["candidates"]),original)
            results.append({"fixture":index,"seconds":elapsed,"evidence_valid":True,"expected":sorted(expected),"actual":sorted(actual),"exact_match":actual==expected})
        except (ValueError,KeyError,TypeError):
            results.append({"fixture":index,"seconds":elapsed,"evidence_valid":False,"exact_match":False})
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
