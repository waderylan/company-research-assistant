"""Wait for logged shutdown of the final revision without waking the service."""

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from cloud_setup import gcloud

final = json.loads(Path("artifacts/m14/final-deployed-at.json").read_text(encoding="utf-8"))
token = gcloud("auth", "print-access-token")
query = ('resource.type="cloud_run_revision" AND resource.labels.service_name="csci599-a2" '
         f'AND resource.labels.revision_name="{final["revision"]}" AND timestamp>"{final["ready_at"]}" '
         'AND (textPayload:"Application shutdown complete." OR textPayload:"Finished server process")')
with httpx.Client(headers={"Authorization": "Bearer " + token, "x-goog-user-project": "csci-599-hw2"}, timeout=60) as client:
    for _ in range(90):
        response = client.post("https://logging.googleapis.com/v2/entries:list", json={
            "resourceNames": ["projects/csci-599-hw2"], "filter": query, "orderBy": "timestamp desc", "pageSize": 1})
        if response.status_code != 200:
            raise RuntimeError(f"Idle observation failed: HTTP {response.status_code}")
        entries = response.json().get("entries", [])
        if entries:
            entry = entries[0]
            proof = {"revision": final["revision"], "deployed_at": final["ready_at"],
                     "shutdown_at": entry["timestamp"], "observed_at": datetime.now(timezone.utc).isoformat(),
                     "message": entry.get("textPayload"), "instance_id": entry.get("labels", {}).get("instanceId"),
                     "method": "Cloud Logging control-plane read only; no app HTTP request since final deploy"}
            Path("artifacts/m14/idle-shutdown-proof.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
            print("Final revision idle shutdown observed; sending the first public request", flush=True)
            break
        time.sleep(20)
    else:
        raise TimeoutError("Final revision has no logged idle shutdown after 30 minutes")
for mode, output in (("cold", "cold-idle"), ("warm", "warm-idle"), ("artifacts", "artifacts-final")):
    subprocess.run([sys.executable, "deploy/supplemental_checks.py", "--mode", mode,
                    "--output", f"artifacts/m14/{output}.json"], check=True)
print("Final cold, warm and Quant artifact checks complete", flush=True)
