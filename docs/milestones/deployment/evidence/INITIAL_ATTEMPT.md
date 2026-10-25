# M14 partial deployment report — 2026-10-24

Owner: Rylan Wade. This report records an interrupted deployment attempt; M14 is incomplete. The [milestone index](../../README.md) owns status.

## Release and local verification

- The Claude Code handoff is `caa841bac918d380796e7c5fbc2d6542eaa4f3fb`, whose commit states that its work is done and another agent is waiting. The source worktree was clean and the remote matched. `m14-deploy` branches from that commit in `hw2-deploy`.
- Code from the rejected `m15-grader-readiness` branch was not used. Prepared corpus, financial data and index were copied from `hw2-pre-deploy`; the four runtime credentials were read from the explicitly authorized `HW2/.env` without printing or copying their values into evidence.
- `uv sync --locked` succeeds. `docker build -t hw2-m14:caa841b .` succeeds from the clean source checkout. Image ID: `sha256:ccce331e69e8f43f4e010f5429a7b3fcc8c114fedb954f60f9dcdc275e28966a`; Docker reports image size 439,369,497 bytes.
- Local container `hw2-m14-local` remains available on port 8085, with 2 GiB memory, one CPU, runtime environment variables only and no mounts (`HostConfig.Binds=null`). No container was deleted. Reviewer: Gemini, input cap 15,000 tokens; risk live checks off.
- [Local capture](LOCAL_ACCEPTANCE.json): G01 bare greeting returns HTTP 200 in 2.53 s, no errors; it emits an answer event without token events, so token TTFT is unavailable. G05 bare filing question returns HTTP 200 in 40.27 s, answer TTFT 34.75 s, filing citations, all three generation providers and no errors or Tavily calls. The answer identifies the reported margins, Blackwell transition and H20 charge.
- After the requests, `docker stats` reports 380.9 MiB container memory and `docker ps -s` reports a 233 MB writable layer. These are local observations, not Cloud Run memory measurements or isolated SQLite copy-up measurements.

## Cloud state and stop condition

Every gcloud command used `--project csci-599-hw2`. Billing is linked; the active account is the expected account. Nothing in HW1 was accessed or changed.

Completed commands:

```powershell
git fetch origin
git worktree add ../hw2-deploy -b m14-deploy origin/pre-deploy-hardening
gcloud billing projects describe csci-599-hw2 --project csci-599-hw2 --format=json
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com monitoring.googleapis.com billingbudgets.googleapis.com --project csci-599-hw2 --quiet
gcloud artifacts repositories create hw2 --repository-format=docker --location us-west1 --description='CSCI 599 Assignment 2 images' --project csci-599-hw2 --quiet
gcloud iam service-accounts create csci599-a2-runtime --display-name='CSCI 599 A2 runtime' --project csci-599-hw2 --quiet
gcloud auth configure-docker us-west1-docker.pkg.dev --project csci-599-hw2 --quiet
```

Created resources: Artifact Registry repository `projects/csci-599-hw2/locations/us-west1/repositories/hw2`; runtime service account `csci599-a2-runtime@csci-599-hw2.iam.gserviceaccount.com`. Docker credential configuration now includes `us-west1-docker.pkg.dev`.

Budget-alert setup hit the user-specified stop rule:

1. `gcloud monitoring channels list --project csci-599-hw2 --format=json` fails because `channels` is not in the stable CLI command group.
2. `gcloud beta monitoring channels list --project csci-599-hw2 --format=json` cannot run because the beta component is absent and automatic noninteractive installation fails. A beta help lookup reports the same missing component.

Deployment stopped after these failures. No notification channel or budget was created. A future authorized continuation can use the stable Cloud Monitoring REST API rather than installing beta components. No project, cloud resource or local file was deleted.

No secrets were created, no image was pushed and no Cloud Run service or revision was deployed. No service URL exists, and `.cloud-run-url` has not been created. There is therefore no deployment rollback command to run for this attempt. The created repository and runtime account remain in place; do not delete them during continuation.

## Measurements and remaining work

| Measurement | Result and basis |
| --- | --- |
| Cold-start TTFT | Not measured; Cloud Run not deployed |
| Warm TTFT and total | Not measured on Cloud Run; local filing TTFT 34.75 s and total 40.27 s |
| Container memory | Local observation 380.9 MiB after two requests; deployed measurement outstanding |
| Local cost per request | Greeting $0.00048482; filing $0.02580528; token estimates |
| Deployed cost per request | Not measured |
| Four simultaneous requests | Not run |
| Deployed RAGAS: four scores | Not run; no deployed result file or invented scores |
| Deployment-dependent checklist | All three Missing rows remain Missing; prerequisites not satisfied |

Spend for this attempt: Nebius $0.01867460, Gemini $0.00761550, NVIDIA $0, Tavily 0 credits. Cloud charges are not yet measured. The [usage ledger](USAGE.md) distinguishes the pre-run estimate from observed token estimates. No product-code defect was investigated or fixed during this attempt; existing M15 limitations remain in its report.

Corrections established for the stale draft, to apply when deployment resumes: existing project `csci-599-hw2` and region `us-west1`; service `csci599-a2`; Artifact Registry repository `hw2`; no global default-project change; all four secrets required for this release; Gemini review with the 15,000-token cap; NVIDIA pacing retained; maximum one instance, concurrency four and 2 GiB; timeout selected with margin from the slowest probes; deployed static-worker RAGAS with the existing local Codex judge, web disabled, development and held-out cohorts, preserving earlier files. The existing RAGAS capture script only invokes the worker locally; public-URL capture needs deployment instrumentation before that requirement can be claimed.

After deployment continuation and verification, Rylan Wade still writes `PROCESS_LOG.md`, builds the final archive with `scripts/export_submission.py` and submits the archive and public URL. The process log was not changed.
