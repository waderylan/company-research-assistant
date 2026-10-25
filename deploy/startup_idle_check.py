"""Observe natural idle shutdown, then measure the first browser visit and prompt."""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from cloud_setup import gcloud
from startup_checks import measure


deployment = json.loads(Path("artifacts/m14/startup-deployed-at.json").read_text(encoding="utf-8"))
token = gcloud("auth", "print-access-token")
query = ('resource.type="cloud_run_revision" AND resource.labels.service_name="csci599-a2" '
         f'AND resource.labels.revision_name="{deployment["revision"]}" AND timestamp>"{deployment["ready_at"]}" '
         'AND (textPayload:"Application shutdown complete." OR textPayload:"Finished server process")')
with httpx.Client(headers={"Authorization": "Bearer " + token, "x-goog-user-project": "csci-599-hw2"}, timeout=60) as client:
    for attempt in range(90):
        response = client.post("https://logging.googleapis.com/v2/entries:list", json={
            "resourceNames": ["projects/csci-599-hw2"], "filter": query, "orderBy": "timestamp desc", "pageSize": 1})
        if response.status_code != 200:
            raise RuntimeError(f"Idle observation failed: HTTP {response.status_code}")
        entries = response.json().get("entries", [])
        if entries:
            entry = entries[0]
            proof = {**deployment, "shutdown_at": entry["timestamp"], "observed_at": datetime.now(timezone.utc).isoformat(),
                     "instance_id": entry.get("labels", {}).get("instanceId"), "message": entry.get("textPayload"),
                     "method": "Cloud Logging reads only; no public HTTP polling or forced scaling changes"}
            Path("artifacts/m14/startup-idle-proof.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
            print("Natural idle shutdown observed; starting the first browser visit and an early question.", flush=True)
            break
        if attempt % 3 == 0:
            print("Waiting for natural idle shutdown; control-plane reads only.", flush=True)
        time.sleep(20)
    else:
        raise TimeoutError("No natural idle shutdown observed after 30 minutes")
base = Path(".cloud-run-url").read_text().strip()
sys.excepthook = lambda kind, error, tb: print(f"Cold browser check failed: {kind.__name__}; inspect redacted local evidence", file=sys.stderr)
asyncio.run(measure(base, 3, Path("artifacts/m14/startup-public-idle.json"), early_question=True))
print("Idle-cold and warm browser measurements complete.", flush=True)
