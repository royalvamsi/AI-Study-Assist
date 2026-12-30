# Release checklist

**Status — verified as a local release candidate. Public deployment remains gated.**

## Local passes

- 36 backend tests, two streaming parser tests, TypeScript, production build and Ruff on active service modules.
- Two Chrome journeys on both SQLite and PostgreSQL 17, covering scan recognition and citation navigation as well as the study workflow including upload, cited answer, timed practice, retry, card review, planning, calendar download, analytics, privacy controls, recommendation filters and account deletion. The dashboard was checked at six widths.
- PostgreSQL 17 migration, rollback, schema comparison and restoration of a synthetic record passed locally and in Docker. Both Chrome journeys passed through Nginx with the external OCR worker. Redis responded to PING.
- SQLite migrations up to 002, rollback to 001, upgrade and schema comparison. Upload lease recovery and competing claimants tested.
- 150 component cases, five offline comparisons, 12 separate retrieval questions and 60 requests from six concurrent local accounts. See [results](../evaluation/release.json).
- Mock provider, cost, object storage, source number checks and catalog freshness tests.

## External gates

- Six synthetic live Groq checks passed. See [live results](../evaluation/live-report.json). Measure quality on independently reviewed student tasks, streaming failures, rate limits, provider-specific model costs and semantic citation support.
- Run Linux CI with Docker, PostgreSQL, Redis, Tesseract, backup recovery and Oxlint. Verify optional FastEmbed models and object storage against the intended services. Exercise restarts and monitor queue lag.
- Validate HTTPS, proxy trust, abuse limits, account lifecycle, privacy terms, telemetry delivery and alerts. Load test with representative files, provider traffic and parallel writes. Test screen readers and physical devices.
- Establish release thresholds with the operator. Local fixture latency is not a production SLO.

## Product limits

The agent selects a bounded tool plan. Failed and interrupted API requests can resume using their saved goal. Completed quizzes, decks and plans are reused. Finished requests replay saved answers. A crashed request lease expires after ten minutes. The plan is selected again on recovery, so this is tool-boundary recovery rather than token-level replay. The planner schedules document topics and prior mistakes. Calendar reminders require importing the file. Adaptive difficulty uses recent quiz accuracy. Short answers use an AI rubric when Groq is configured and evidence quotation checks pass. Otherwise term coverage is displayed. Neither is suitable for high-stakes exam grading without human review. The reviewed catalog snapshot adapter requires authorized data. No live stores, payment flow or third-party price verification are included. Advanced learning analytics, broader agent fault-injection testing and complete model comparisons remain open.
