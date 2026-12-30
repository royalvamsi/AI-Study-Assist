# Offline evaluation

Run python evaluation/evaluate.py from the root after installing backend requirements. It builds its own temporary SQLite database and disables live inference. It writes report.json and appends a summary to benchmark_history.jsonl. Set BUILD_REVISION for a labeled local run. CI supplies GITHUB_SHA.

The v2 fixtures comprise 25 direct retrieval, 20 paired source, 20 lexical abstention, 20 routing, 20 quiz-plus-plan, 10 follow-up memory, 15 catalog ranking, 10 schedule and 10 simulated router timeout checks. The last group verifies fallback only.

An exact match succeeds. Exceptions are unavailable and fail the release check. Timing measures local fixture execution. It excludes network latency. The suite is generated from a small shared corpus with repeated templates and is not a held-out student dataset. Use Settings → Developer evaluation to filter and export the latest report with an admin token.

Next collect independently labeled cases for evidence recall, claim-level citations, model abstention, tool arguments, full task success, latency and cost. Run repeated paired trials on a frozen test set before comparing model quality.
