# AI Study Assist · Milo

[![Verify](https://github.com/royalvamsi/AI-Study-Assist/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/royalvamsi/AI-Study-Assist/actions/workflows/verify.yml) [![License MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Milo turns course material into answers you can trace to the original page, quizzes you can practice with, and revision plans that fit your schedule. It also compares study resources against your budget and available time.

**[Try the live demo](https://ai-study-assist-royalvamsi.onrender.com/)** · [Tech stack](#tech-stack) · [Architecture](#architecture) · [Quick start](#quick-start) · [Testing](#testing) · [Deployment](#deployment) · [Documentation](#documentation)

## Tech stack

| Layer | Technologies | Role |
| --- | --- | --- |
| Web | React 19, TypeScript, Vite, KaTeX | Study workspace, streamed answers and math rendering |
| API | Python 3.13, FastAPI, Uvicorn | Sessions, uploads, JSON endpoints and Server-Sent Events (SSE) |
| Document processing | pypdf, python-docx, python-pptx, Tesseract, Poppler | Text extraction, OCR and source locations |
| Retrieval and generation | BM25, optional hybrid search and Groq | Rank passages, build context and generate answers |
| Persistence | SQLAlchemy, Alembic, SQLite or PostgreSQL | Accounts, study history and the ingestion queue |
| Shared services | Redis, optional S3-compatible storage | Production rate limits, worker heartbeat and temporary uploads |
| Delivery | Docker Compose, Nginx, Render, GitHub Actions | Local integration stack, hosting and CI |
| Testing | pytest, Vitest, Playwright | API, streaming client and browser journeys |

## Architecture

```mermaid
flowchart TD
    UI["React study workspace"] -->|Upload or ask| API["FastAPI"]
    API -->|Queue upload| DB[("SQLite or PostgreSQL")]
    DB -->|Claim job| Worker["Ingestion worker"]
    Worker -->|Save passages and source locations| DB
    API -->|Run study task| Study["Study tools"]
    DB -->|Selected documents for this account| Search["BM25 or hybrid retrieval"]
    Study -->|Find evidence| Search
    Search --> Answer["Compose answer with citations"]
    Answer -.->|Optional generation| Groq["Groq"]
    Groq -.->|Generated text| Answer
    Answer -->|Stream via FastAPI and SSE| UI
    API -.->|Production quotas| Redis[("Redis")]
    Worker -.->|Heartbeat| Redis
```

**From upload to citation**

1. **Ingest.** Upload a PDF, DOCX, PPTX, text file, Markdown file or image. The worker extracts text, runs OCR when needed and saves overlapping passages with source references.
2. **Retrieve.** Select a ready document and ask a question. Milo ranks passages from the selected documents owned by your account. The default BM25 search runs without a model key.
3. **Verify.** Open a citation to inspect the extracted page or slide. Reference checks can flag invalid links and unmatched numbers, but they cannot establish that a claim follows from the source.
4. **Practice.** Generate quizzes and flashcards, review feedback and plan revision. Use resource comparison to weigh cost and study time.

Compose runs the worker separately. The Render service bundles it with the API. See [system design](docs/architecture.md) and [retrieval details](docs/rag-pipeline.md).

## Product tour

Create an account with an email and a password of at least ten characters. Upload a sample chapter in **Library**. Once it shows **Ready**, select it and ask a question such as “What are the three main ideas in this chapter?”

![Milo workspace in Chrome](docs/home-1440.png)

[Mobile welcome](docs/welcome.png) · [Mobile dashboard](docs/home-390.png) · [Resource comparison](docs/compare.png)

## Quick start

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

## Configuration

Set local variables in a root `.env` file and restart the API after changes. See [the example configuration](.env.example). Keep credentials out of Git and browser code.

| Capability | Setup |
| --- | --- |
| Local study | Leave `GROQ_API_KEY` unset for passage extraction, sentence-based exercises and deterministic planning. |
| Model generation | Set `GROQ_API_KEY` and optionally `GROQ_MODEL`. Groq may receive prompts, selected passages, prior messages and learning preferences. |
| OCR outside Docker | Install Tesseract for images and Poppler for scanned PDFs. Add both to PATH or set `TESSERACT_PATH` for Tesseract. |
| Hybrid retrieval | Install [semantic dependencies](backend/requirements-semantic.txt), allow model downloads and set `HYBRID=1`. This optional path has not been performance-tested. |

## Testing

Run from the repository root after installing the Python and frontend dependencies. Set `STUDY_OCR_TEST=1` to include scan upload and citation navigation.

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

## Deployment

The [Render Blueprint](render.yaml) defines a Docker web service and a Redis-compatible cache. Supply a PostgreSQL `DATABASE_URL` and the requested `GROQ_API_KEY` through Render. The [startup script](backend/hosted.py) runs Alembic migrations before serving the frontend and API together with a bundled worker.

The Blueprint sets `autoDeployTrigger: off`. For services using that setting, deploy the intended commit manually after merging. Verify both endpoints after deployment.

| Endpoint | Expected result | What it checks |
| --- | --- | --- |
| [`/api/health`](https://ai-study-assist-royalvamsi.onrender.com/api/health) | `{"status":"online"}` | Render health check and bundled worker activity |
| [`/api/status`](https://ai-study-assist-royalvamsi.onrender.com/api/status) | `{"status":"ok"}` | Readiness, including the worker heartbeat and stalled ingestion jobs in production |

If the demo returns 502, retry after a minute. If it persists, record the request ID and time, then check Render’s deployment and runtime logs for startup or migration errors.

### Operational checks

Read [the operations guide](docs/operations.md) for Alembic migrations, external workers, Redis, tracing, private upload storage, catalog snapshots and live tests. The [release probe](evaluation/release.json) uses six local clients and a separate small retrieval corpus. It excludes Groq and external services.

Live Groq passed six synthetic checks for citation, quiz generation, resource routing, abstention and rubric assessment. See [live report](evaluation/live-report.json). No personal study documents were used.

## Security and data retention

Use sample material on the hosted demo. Deleting an upload leaves saved answers and practice history in the account. Registration has no email verification or password recovery. Review the [trust boundaries](docs/security.md) and [release checklist](docs/upgrade-plan.md) before accepting public uploads.

## Documentation

| Area | Start here |
| --- | --- |
| Frontend | [Workspace entry point](frontend/src/main.tsx) · [Design system](docs/design-system.md) · [Frontend guide](frontend/README.md) |
| Backend | [API routes](backend/main.py) · [Agent design](docs/agent-design.md) · [Retrieval](docs/rag-pipeline.md) |
| Evaluation | [Methodology](docs/evaluation.md) · [Experiments](docs/experiments.md) · [Failure analysis](docs/failure-analysis.md) · [Course comparison](docs/checkout.md) |
| Infrastructure | [HTTPS deployment](docs/deployment.md) · [Operations](docs/operations.md) · [CI workflow](.github/workflows/verify.yml) |

**Migrating from v1** — Update clients using `/ask`, `/ask-stream` or `/agent` to use `POST /api/run` for streamed responses. Existing Chroma files remain untouched. Re-upload original documents to the intended account.

## Contributing

Create a feature branch, run the [test suite](#testing) and open a pull request against `main`. Include the behavior changed, verification steps and any migration or configuration requirements.

## License

Released under the [MIT License](LICENSE).
