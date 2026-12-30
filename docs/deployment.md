# Staging runbook

For a local Compose trial copy .env.example to .env without overwriting existing credentials. Set POSTGRES_PASSWORD to a long random URL-safe value. Use docker compose config --quiet and docker compose up --build from the root. Open http://127.0.0.1:8080 and verify /api/health and /api/ready. Compose provides Nginx, FastAPI, Tesseract, Poppler and PostgreSQL. The local stack and a separate HTTPS stack passed browser checks.

SQLite defaults to study.db in the launch directory. For PostgreSQL use DATABASE_URL with postgresql+psycopg. SQLAlchemy creates absent tables on startup. Compose runs Alembic migrations before the API and worker start. There is no automatic v1 ownership inference. See [operations](operations.md). Back up old files and re-upload each original under its intended account. Verify text, page references and document counts. Keep the old installation until the import is verified.

Stop writes before a SQLite backup. For PostgreSQL use pg_dump in custom format and test pg_restore against an empty staging database. Compare row counts and practice history before switching traffic. Roll back to the prior app and matching database snapshot if validation fails.

Public deployment and external alert delivery remain unverified.

## HTTPS host

Use a dedicated host with Docker Compose supporting !override. Keep the API, Redis and PostgreSQL ports private. This configuration expects Nginx to receive traffic directly. It replaces the client address header for login quotas. If another proxy is added, configure its trusted addresses and test attribution first.

1. Supply POSTGRES_PASSWORD (random URL-safe value), GROQ_API_KEY if using live AI, TLS_DIR and CATALOG_FILE through the host environment or secret manager. Keep files outside Git. TLS_DIR contains fullchain.pem and privkey.pem for the domain. CATALOG_FILE is an absolute path to approved JSON readable by the study user. See [checkout evaluation](checkout.md).
2. The HTTPS binding defaults to 127.0.0.1:8443. For a public host, approve DNS and firewall settings first, then set HTTPS_BIND to the intended interface and port 443. Configure certificate renewal and reload Nginx after renewal.
3. Back up the database. Run the following on a staging host first.

```sh
docker compose -f docker-compose.yml -f compose.production.yml config --quiet
docker compose -f docker-compose.yml -f compose.production.yml up --build -d --wait
```

4. Verify the site and /api/status from outside. Validate TLS, secure cookies, upload, account deletion and course source links. Schedule encrypted off-host backups and periodic restore drills. Confirm recovery targets, retention, access controls, privacy terms and account recovery before accepting users.
5. On an independent machine with httpx installed, set STATUS_URL to the full HTTPS /api/status URL and ALERT_WEBHOOK to a secret HTTPS endpoint accepting a JSON text field. Supervise python backend/monitor.py. It checks every 30 seconds, reports three consecutive failures and reports recovery. Check real delivery and retain an independent monitor for the monitoring process itself. For tracing configure OTEL_EXPORTER_OTLP_ENDPOINT on the API and verify ingestion with the selected provider.
6. /api/status checks database and Redis availability, a 180-second worker heartbeat and uploads older than 30 minutes. A long OCR job can expire the heartbeat. Check worker logs before intervention. Provider availability and answer quality require separate synthetic probes.

## Local evidence

The disposable HTTPS run used a self-signed certificate explicitly trusted by the HTTP test. Eight accounts made 200 timed state and comparison calls. Median 49.52 ms, p95 66.99 ms and p99 69.42 ms. All passed. Login and cleanup were outside those percentiles. This excludes sustained writes, remote AI, network transit and OCR throughput. Reproduce with the final verify.yml step on an isolated runner. The browser skips certificate trust only for the loopback test URL. The worker interruption drill shortened the heartbeat expiry and observed 200, 503 and 200 after recovery. Webhook delivery was mocked.

## Free portfolio target

The Render Blueprint uses one Free Docker web service and one Free Key Value in Singapore. Use a dedicated free workspace without a payment method, with no existing free cache or competing service. Check current plan limits and decline paid upgrades. Attach a fresh Neon Free direct PostgreSQL URI with TLS as DATABASE_URL. Supply GROQ_API_KEY only as a service secret using a free-only project. Never commit secrets or migrate a personal library into the public demo.

The image runs Alembic before serving traffic. The hosting edge handles HTTPS. One application process serves static files and the API, with one serial upload processor. A shared instance login quota applies to all visitors. The bundled catalog contains nine dated courses. The refresh thread checks provider metadata and caches verified INR prices in Redis. See [merchant checks](checkout.md). Automatic deploys are disabled. Use the provider URL, test /api/status after waking the app and verify a synthetic sign-in, upload, search, OCR and deletion. A restart can delay a claimed upload until its 30-minute lease expires.

Use provider notifications for downtime. Do not run continuous external polling against a sleeping free service. The database and service can suspend at quota. No uptime guarantee or live pricing is implied. For a larger audience use the isolated worker configuration and review privacy, registration abuse and provider budgets first.
