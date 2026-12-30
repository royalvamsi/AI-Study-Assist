# AI Study Assist · Milo

Turn course notes into cited answers, practice sessions and revision plans. Compare study resources under time and budget constraints.
[Open the live demo](https://ai-study-assist-royalvamsi.onrender.com/) · [Check service status](https://ai-study-assist-royalvamsi.onrender.com/api/status) · [Release checklist](docs/upgrade-plan.md)

## Try Milo

1. Create an account with an email and a password of at least ten characters.
2. Upload a sample chapter in **Library**. Once it shows **Ready**, select it and ask a question.
3. Follow a citation back to the source, then generate a quiz to test your understanding.

Use sample material in the hosted demo. When Groq is enabled, prompts and selected passages go to Groq. For private study, run locally with `GROQ_API_KEY` unset.

![Milo workspace in Chrome](docs/home-1440.png)

[Mobile welcome](docs/welcome.png) · [Mobile dashboard](docs/home-390.png) · [Resource comparison](docs/compare.png)

## Run locally

### Docker Compose

For the full stack with PostgreSQL 17, Redis and a separate ingestion worker, set `POSTGRES_PASSWORD` in the repository root’s `.env` file. Use a unique URL-safe password and keep the file out of Git. From the repository root, run

```powershell
docker compose up --build -d --wait
Invoke-RestMethod http://127.0.0.1:8080/api/status
```

Open [Milo on port 8080](http://127.0.0.1:8080/). Stop the stack with `docker compose down`.

### Python and Node.js

For local development without Docker, use Python 3.13 and Node.js 24 to match CI. Run these PowerShell commands from the repository root. Skip virtual environment creation if it already exists.

```powershell
python -m venv venv
./venv/Scripts/python -m pip install -r backend/requirements.lock
./venv/Scripts/python -m uvicorn main:app --app-dir backend --port 8000
```

In another terminal at the repository root, run the following commands. Skip npm ci if the installed dependencies are already current.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1
```

Open the printed URL, normally http://127.0.0.1:4173. Use npm run dev for hot reload. The UI proxies /api to port 8000. On Linux use venv/bin/python and npm. API documentation is at http://127.0.0.1:8000/docs.

Local mode extracts passages with BM25, makes sentence-based exercises and runs a deterministic planner. A root .env file can enable Groq with GROQ_API_KEY and GROQ_MODEL. Restart the API after changing it. Groq receives relevant prompts and selected passages. Only enable it for documents you have permission to share. Install Tesseract for images and Poppler for scanned PDFs. Put both on PATH or use TESSERACT_PATH for the Tesseract executable. Windows also checks the standard Program Files installation. Set STUDY_OCR_TEST=1 to include scan upload and citation navigation in the browser suite. Optional semantic search needs the extra requirements described in [RAG](docs/rag-pipeline.md).

## Validate

```powershell
./venv/Scripts/python -m pytest backend/tests -q
./venv/Scripts/python evaluation/evaluate.py
./venv/Scripts/python evaluation/experiments.py
./venv/Scripts/python evaluation/release.py
Set-Location frontend
npm.cmd run lint
npx.cmd tsc
npx.cmd vitest run src
npm.cmd run build
Set-Location ..
$env:BROWSER_CHANNEL="chrome"
./venv/Scripts/python frontend/run_browser.py
```

The browser runner uses installed Chrome when BROWSER_CHANNEL is chrome. For Playwright Chromium install it from frontend with npx playwright install chromium and leave BROWSER_CHANNEL unset. It starts an isolated API with a temporary database and rewrites the screenshots using a test account.

Run the checks above against the commit you intend to merge. The browser suite exercises user journeys separately from the backend and streaming parser tests. The [150 offline cases](evaluation/report.json) check deterministic components. They do not establish real model accuracy. See [experiments](docs/experiments.md) and [failure analysis](docs/failure-analysis.md).

## Render deployment

The [Render Blueprint](render.yaml) defines a Docker web service and a Redis-compatible cache. Supply a PostgreSQL `DATABASE_URL` and the requested `GROQ_API_KEY` through Render. The [startup script](backend/hosted.py) runs Alembic migrations before serving the frontend and API together with a bundled worker.

The Blueprint sets `autoDeployTrigger: off`. For services using that setting, deploy the intended commit manually after merging. Verify both endpoints after deployment.

| Endpoint | Expected result | What it checks |
| --- | --- | --- |
| [`/api/health`](https://ai-study-assist-royalvamsi.onrender.com/api/health) | `{"status":"online"}` | Render health check and bundled worker activity |
| [`/api/status`](https://ai-study-assist-royalvamsi.onrender.com/api/status) | `{"status":"ok"}` | Readiness, including the worker heartbeat and stalled ingestion jobs in production |

If the demo returns 502, retry after a minute. If it persists, record the request ID and time, then check Render’s deployment and runtime logs for startup or migration errors.

## Deployment checks

Read [the operations guide](docs/operations.md) for Alembic migrations, external workers, Redis, tracing, private upload storage, catalog snapshots and live tests. The [release probe](evaluation/release.json) uses six local clients and a separate small retrieval corpus. It excludes Groq and external services.

Live Groq passed six synthetic checks for citation, quiz generation, resource routing, abstention and rubric assessment. See [live report](evaluation/live-report.json). No personal study documents were used.

## Engineering notes

[Architecture](docs/architecture.md) · [Agent design](docs/agent-design.md) · [Design system](docs/design-system.md) · [Security](docs/security.md) · [Deployment](docs/deployment.md) · [Evaluation](docs/evaluation.md) · [Interview walkthrough](docs/interview-demo.md)

MIT license. The v2 API uses JSON and a single SSE endpoint. Clients using the old /ask, /ask-stream or /agent endpoints must migrate to /api/run. Existing Chroma files are left untouched. Re-upload the original documents to the correct account.

See the [HTTPS deployment runbook](docs/deployment.md) and [course buying experiment](docs/checkout.md).
