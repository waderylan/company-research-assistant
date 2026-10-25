"""Compare exact retrieved passages across two existing local containers; no LLMs."""

import argparse
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--baseline", default="hw2-m14-local")
parser.add_argument("--candidate", default="hw2-startup-ui-local-8127")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
cases = []
for name in ("ragas_development", "ragas_heldout"):
    cases += [{k: c[k] for k in ("id", "question", "companies", "years")}
              for c in json.loads(Path("tests/fixtures/" + name + ".json").read_text(encoding="utf-8"))["cases"]]
code = '''import json,hashlib
from src.research_index import ResearchIndex
index=ResearchIndex()
cases=json.loads(CASES_JSON)
rows=[]
for case in cases:
    found=[]
    for company in case['companies']:
        for year in case['years']:
            passages=index.search(case['question'],[company],[year],k=4)
            found += [{k:v for k,v in row.items() if k!='distance'} for row in passages]
    rows.append({'id':case['id'],'passages':len(found),'sha256':hashlib.sha256(json.dumps(found,sort_keys=True).encode()).hexdigest()})
print(json.dumps({'fingerprint':index.fingerprint,'count':index.collection().count(),'cases':rows}))
'''.replace("CASES_JSON", repr(json.dumps(cases)))
reports = []
for container in (args.baseline, args.candidate):
    result = subprocess.run(["docker", "exec", "-i", container, "python", "-"], input=code,
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError("Offline retrieval check failed in " + container)
    reports.append(json.loads(result.stdout))
report = {"baseline": args.baseline, "candidate": args.candidate, "network_generation_calls": 0,
          "exact_match": reports[0] == reports[1], "results": reports}
args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
assert report["exact_match"], "Retrieval or fingerprint changed"
print(json.dumps({"exact_match": True, "cases": len(cases), "chunks": reports[1]["count"], "fingerprint": reports[1]["fingerprint"]}))
