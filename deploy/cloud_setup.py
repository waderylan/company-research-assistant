"""Provision HW2 budget alerts and secrets without emitting credential values."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

import httpx
from dotenv import dotenv_values

PROJECT = "csci-599-hw2"
NUMBER = "642623194575"
ACCOUNT = "01E38B-DD4A2F-64E5E1"
RUNTIME = f"csci599-a2-runtime@{PROJECT}.iam.gserviceaccount.com"
GCLOUD = shutil.which("gcloud.cmd") or shutil.which("gcloud")


def gcloud(*args, data=None):
    result = subprocess.run([GCLOUD, *args, "--project", PROJECT, "--quiet"],
                            input=data, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"gcloud {args[0]} {args[1]} failed (exit {result.returncode})")
    return result.stdout.decode().strip()


def budget():
    token = gcloud("auth", "print-access-token")
    with httpx.Client(headers={"Authorization": "Bearer " + token,
                               "x-goog-user-project": PROJECT}, timeout=60) as client:
        def request(method, url, **kwargs):
            result = client.request(method, url, **kwargs)
            if result.is_error:
                raise RuntimeError(f"Cloud API returned HTTP {result.status_code}: {result.json().get('error', {}).get('message', '')}")
            return result.json()

        channel_url = f"https://monitoring.googleapis.com/v3/projects/{PROJECT}/notificationChannels"
        channels = request("GET", channel_url).get("notificationChannels", [])
        channel = next((c for c in channels if c.get("type") == "email" and
                        c.get("labels", {}).get("email_address") == "rylanwwade@gmail.com"), None)
        if channel is None:
            channel = request("POST", channel_url, json={"type": "email", "displayName": "HW2 budget email",
                              "labels": {"email_address": "rylanwwade@gmail.com"}, "enabled": True})
        budget_url = f"https://billingbudgets.googleapis.com/v1/billingAccounts/{ACCOUNT}/budgets"
        budgets = request("GET", budget_url).get("budgets", [])
        found = next((b for b in budgets if b.get("displayName") == "CSCI 599 HW2 monthly alert"), None)
        if found is None:
            found = request("POST", budget_url, json={
                "displayName": "CSCI 599 HW2 monthly alert",
                "budgetFilter": {"projects": [f"projects/{NUMBER}"], "calendarPeriod": "MONTH",
                                 "creditTypesTreatment": "EXCLUDE_ALL_CREDITS"},
                "amount": {"specifiedAmount": {"currencyCode": "USD", "units": "10"}},
                "thresholdRules": [{"thresholdPercent": n, "spendBasis": "CURRENT_SPEND"} for n in (0.5, 0.9, 1.0)],
                "notificationsRule": {"monitoringNotificationChannels": [channel["name"]],
                                   "disableDefaultIamRecipients": False}})
        # Read back the persisted resources, not just the creation response.
        saved = request("GET", "https://billingbudgets.googleapis.com/v1/" + found["name"])
        assert saved["budgetFilter"]["projects"] == [f"projects/{NUMBER}"]
        assert channel["name"] in saved["notificationsRule"]["monitoringNotificationChannels"]
        output = Path("docs/milestones/deployment/evidence/BUDGET.json")
        output.write_text(json.dumps({"budget": saved, "channel_name": channel["name"],
                          "recipient": "Rylan Wade", "email_delivery": "configured; threshold delivery not exercised"}, indent=2), encoding="utf-8")
        print("Project budget and email channel created/reused and verified; $10/month, 50/90/100% alerts")


def secrets(env_file):
    values = dotenv_values(env_file)
    names = ("NEBIUS_API_KEY", "NVIDIA_API_KEY", "GEMINI_API_KEY", "TAVILY_API_KEY")
    if not all(values.get(name) for name in names):
        raise RuntimeError("Required credential missing")
    existing = {name.rsplit("/", 1)[-1] for name in gcloud("secrets", "list", "--format=value(name)").splitlines()}
    for name in names:
        if name not in existing:
            gcloud("secrets", "create", name, "--replication-policy=automatic", "--data-file=-", data=values[name].encode())
        # Existing secrets are preserved. No rotation or new version is performed.
        gcloud("secrets", "add-iam-policy-binding", name, f"--member=serviceAccount:{RUNTIME}", "--role=roles/secretmanager.secretAccessor")
        print(name + ": available; runtime access granted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("budget", "secrets"))
    parser.add_argument("--env-file", type=Path, default=Path("../HW2/.env"))
    args = parser.parse_args()
    budget() if args.action == "budget" else secrets(args.env_file)
