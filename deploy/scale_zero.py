"""Exercise HW2 scale-to-zero, then restore automatic scaling for cold-start measurement."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from cloud_setup import gcloud

token = gcloud("auth", "print-access-token")
url = "https://run.googleapis.com/v2/projects/csci-599-hw2/locations/us-west1/services/csci599-a2"
report = {"started_at": datetime.now(timezone.utc).isoformat()}
with httpx.Client(headers={"Authorization": "Bearer " + token, "x-goog-user-project": "csci-599-hw2"}, timeout=60) as client:
    def patch(scaling):
        response = client.patch(url, params={"updateMask": "scaling"}, json={"scaling": scaling})
        if response.status_code != 200:
            raise RuntimeError(f"HW2 scaling update failed: HTTP {response.status_code}")
        operation = response.json()
        for _ in range(60):
            if operation.get("done"):
                if operation.get("error"):
                    raise RuntimeError("HW2 scaling operation failed")
                return
            time.sleep(3)
            operation = client.get("https://run.googleapis.com/v2/" + operation["name"]).json()
        raise TimeoutError("HW2 scaling operation not complete after 180 seconds")

    try:
        patch({"scalingMode": "MANUAL", "manualInstanceCount": 0})
        report["zero_config"] = client.get(url).json().get("scaling")
        report["zero_confirmed_at"] = datetime.now(timezone.utc).isoformat()
        print("Manual scale-to-zero configured; waiting 60 seconds for instance shutdown", flush=True)
        for _ in range(3):
            time.sleep(20)
    finally:
        patch({"scalingMode": "AUTOMATIC", "minInstanceCount": 0, "maxInstanceCount": 1, "manualInstanceCount": None})
        report["restored_config"] = client.get(url).json().get("scaling")
        report["restored_at"] = datetime.now(timezone.utc).isoformat()
        # The serving frontend can briefly retain the manual-disable state after
        # the control-plane operation completes. Wait without pinging the app.
        time.sleep(20)
        report["ready_for_first_request_at"] = datetime.now(timezone.utc).isoformat()
        Path("artifacts/m14/scale-zero.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Automatic scaling restored: minimum zero, maximum one. No public request sent.", flush=True)
