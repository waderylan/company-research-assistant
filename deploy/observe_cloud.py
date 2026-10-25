"""Read only HW2 Cloud Run metrics and logs; redact URL and credential values."""

import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

from cloud_setup import gcloud

base = Path(".cloud-run-url").read_text().strip()
token = gcloud("auth", "print-access-token")
end = datetime.now(timezone.utc)
start = end - timedelta(hours=1)
service_file = Path("artifacts/m14/service.json")
if service_file.exists():
    created = json.loads(service_file.read_text(encoding="utf-8"))["metadata"]["creationTimestamp"]
    start = datetime.fromisoformat(created.replace("Z", "+00:00")) - timedelta(minutes=5)
output = {"checked_at": end.isoformat(), "metrics": {}}
with httpx.Client(headers={"Authorization": "Bearer " + token, "x-goog-user-project": "csci-599-hw2"}, timeout=60) as client:
    for name in ("container/memory/utilizations", "container/instance_count", "container/startup_latencies", "request_count", "container/billable_instance_time"):
        response = client.get("https://monitoring.googleapis.com/v3/projects/csci-599-hw2/timeSeries", params={
            "filter": f'metric.type="run.googleapis.com/{name}" AND resource.labels.service_name="csci599-a2"',
            "interval.startTime": start.isoformat(), "interval.endTime": end.isoformat(), "view": "FULL", "pageSize": 1000})
        output["metrics"][name] = response.json() if response.status_code == 200 else {"http_status": response.status_code}
logs = gcloud("logging", "read", 'resource.type="cloud_run_revision" AND resource.labels.service_name="csci599-a2"',
              "--freshness=3h", "--limit=2000", "--format=json")
secrets = [value for key, value in dotenv_values("../HW2/.env").items() if key.endswith("_API_KEY") and value]
output["credential_value_found_in_cloud_logs"] = any(secret in logs for secret in secrets)
for secret in secrets:
    logs = logs.replace(secret, "[REDACTED]")
output["logs"] = json.loads(logs.replace(base, "[URL REDACTED]"))
Path("artifacts/m14/cloud-observations.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
Path("artifacts/m14/cloud-observations-" + end.strftime("%Y%m%dT%H%M%SZ") + ".json").write_text(json.dumps(output, indent=2), encoding="utf-8")
print(json.dumps({"metric_series": {k: len(v.get("timeSeries", [])) for k, v in output["metrics"].items()},
                  "cloud_logs": len(output["logs"]), "credential_value_found": output["credential_value_found_in_cloud_logs"]}))
