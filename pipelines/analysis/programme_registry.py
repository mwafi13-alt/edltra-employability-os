"""Local programme registry. No institutional curriculum is bundled."""
import json
import re
from pipelines.database.connection import ROOT

def validate_registry(data):
    if not isinstance(data,dict) or set(data)!={"programmes"} or not isinstance(data["programmes"],list):
        raise ValueError("Invalid registry")
    result={}
    for row in data["programmes"]:
        if not isinstance(row,dict) or set(row)!={"code","title","duration_years"}:
            raise ValueError("Invalid programme fields")
        code,title,years=row["code"],row["title"],row["duration_years"]
        if not isinstance(code,str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{1,39}",code) or code in result:
            raise ValueError("Invalid or duplicate programme code")
        if not isinstance(title,str) or not title.strip() or type(years) is not int or years!=2:
            raise ValueError("Expected named two-year programme")
        result[code]=row.copy()
    return result

def load_registry():
    folder=ROOT/"config/private"
    path=folder/"programmes.json"
    if folder.resolve()!=folder or path.resolve()!=path:
        raise ValueError("Registry must remain local")
    if not path.exists():
        return {}
    return validate_registry(json.loads(path.read_text(encoding="utf-8")))

def require_programme(code,registry=None):
    # Preserve the existing pilot when no registry has been configured.
    registry=load_registry() if registry is None else registry
    if not isinstance(code,str) or (code not in registry and code!="TS_GTL"):
        raise ValueError("Unknown programme")
    return code

if __name__=="__main__":
    registry=load_registry()
    print(json.dumps({"registered_programmes":len(registry),"legacy_pilot_supported":True,"status":"configured" if registry else "awaiting_local_registry"},indent=2))
