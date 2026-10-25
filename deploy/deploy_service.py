"""Deploy the HW2 image; keep its URL in the ignored .cloud-run-url file only."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--image", default="us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:caa841b")
parser.add_argument("--measurement", action="store_true")
args = parser.parse_args()
keys = ("NEBIUS_API_KEY", "NVIDIA_API_KEY", "GEMINI_API_KEY", "TAVILY_API_KEY")
command = [shutil.which("gcloud.cmd") or "gcloud", "run", "deploy", "csci599-a2",
           "--project", "csci-599-hw2", "--region", "us-west1", "--platform", "managed",
           "--image", args.image, "--allow-unauthenticated", "--memory", "2Gi", "--cpu", "1",
           "--concurrency", "4", "--timeout", "900", "--min-instances", "0", "--max-instances", "1",
           "--service-account", "csci599-a2-runtime@csci-599-hw2.iam.gserviceaccount.com",
           "--set-env-vars", "GENERATION_PROFILE=api,RISK_LIVE_CHECK=off,REVIEW_PROVIDER=gemini,REVIEW_GEMINI_MAX_INPUT_TOKENS=15000",
           "--set-secrets", ",".join(f"{k}={k}:latest" for k in keys), "--format=json", "--quiet"]
if args.measurement:
    command += ["--command", "python", "--args=-m,uvicorn,deploy.measurement:app,--host,0.0.0.0,--port,8080"]
else:
    command += ["--command=", "--args="]
result = subprocess.run(command, capture_output=True, text=True)
if result.returncode:
    print(re.sub(r"https://\S+\.run\.app\S*", "[URL REDACTED]", result.stderr))
    raise SystemExit(result.returncode)
service = json.loads(result.stdout)
url = service["status"]["url"]
Path(".cloud-run-url").write_text(url + "\n", encoding="utf-8")
saved = json.loads(json.dumps(service).replace(url, "[URL REDACTED]"))
out = Path("artifacts/m14/service-measurement.json" if args.measurement else "artifacts/m14/service.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(saved, indent=2), encoding="utf-8")
print("Deployed revision " + service["status"]["latestReadyRevisionName"] + "; URL saved to .cloud-run-url")
