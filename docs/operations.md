# Operations and verification

## Database and uploads

From the project root, activate the virtual environment. Set DATABASE_URL to the intended database. Back up the database and check the target before running alembic upgrade head. Set MANAGED_SCHEMA=1 for the API and worker. Compose performs this step automatically using its migrate service. Revision 001 adopts the original SQL tables. Revision 002 adds ingestion_jobs. A downgrade to 001 refuses to remove a nonempty queue. Restore a verified snapshot for older schemas.

By default an upload enqueues the input and schedules processing in the API. Run python backend/jobs.py to recover stranded development uploads. For continuous recovery set WORKER_MODE=external and start python backend/jobs.py as a supervised worker with the same database. Compose does this automatically. A claim expires after 30 minutes. A malformed document gets a failed status and needs a fresh upload. Storage failures retry with backoff.

Use REDIS_URL for cross-process request limits and passage-ID caching. Compose uses an internal Redis service. Set UPLOAD_BUCKET and appropriate AWS credentials only for an authorized private bucket. S3_ENDPOINT is optional. Limit access to the pending/ prefix. Configure a short lifecycle expiration on that prefix before enabling uploads. Deletion, retries or process failures can leave temporary objects. Disable public reads. Do not use the temporary bucket as a document archive.

## Resource Explorer

By default the UI labels the synthetic catalog. To use a reviewed snapshot set CATALOG_PATH to a server-readable JSON array. In Compose mount the file read-only and set its container path on api. Example schema with intentionally historical sample data follows.

```json
[{"title":"Python basics","provider":"Example","price":300,"currency":"INR","hours":8,"certificate":true,"projects":true,"beginner":true,"language":"English","topics":["Python"],"source":"https://example.org/course","verified":"2020-01-01"}]
```

The importer normalizes title and provider, prefers newer records and excludes same-date conflicts, non-INR listings and dates outside the past 30 days. The operator supplies the verification date. No external URL is fetched.

## Provider and monitoring

Store GROQ_API_KEY in the ignored root .env. A live check can consume quota. After authorizing usage run python evaluation/live.py --run-live. This uses two synthetic prompts with an isolated database and checks routing, a cited date and quiz creation. It does not upload your library.

Set INPUT_USD_PER_MILLION and OUTPUT_USD_PER_MILLION only when the configured models share those rates. Missing usage stays unavailable. A single blended rate can be inaccurate when routing across models. Set OTEL_EXPORTER_OTLP_ENDPOINT for an authorized OTLP HTTP collector. Spans contain run IDs, completion status and action labels. Configure alerts in the monitoring system for failures, stalled workers, expired leases and latency. Verify delivery before relying on them.

## Local release probe

Run python evaluation/release.py. The latest evaluation/release.json includes exact fixture labels, ranked results, metrics and timing. Precision averages the fraction of returned passages relevant to each answerable query, up to three passages. The fixture is separate from the original benchmark and has not been independently labeled by students. The load probe uses FastAPI TestClient and SQLite. It excludes real HTTP, proxies, remote inference and cold OCR startup.

GitHub Actions is configured to build and test a disposable Compose stack. Its cleanup removes only CI volumes. Never run the CI volume cleanup on a database with user data.

## Local PostgreSQL verification

Build the frontend first. With PostgreSQL client tools on PATH and PGPASSWORD set for the local postgres administrator, run `./venv/Scripts/python evaluation/postgres_check.py` from the repository root. Use only a development server on loopback. The script creates two temporary databases, checks migration rollback and upgrade, exercises the browser suite, verifies a dump and restore and drops the test databases. Set BROWSER_CHANNEL=chrome and STUDY_OCR_TEST=1 for installed Chrome and real scan coverage. Clear PGPASSWORD after testing. Keep the Compose POSTGRES_PASSWORD separate from the host administrator credential.
