# Paired experiments

Run python evaluation/experiments.py. See [the measured results](../evaluation/comparisons.json). Each comparison changes one local decision rule on a deliberately targeted subset. Timings are single-run measurements and should not be extrapolated to production.

| Comparison | Cases | Baseline | Candidate |
|---|---:|---:|---:|
| Retrieve one or two sources for paired questions | 20 | 0% | 100% |
| One or both required actions | 25 | 0% | 100% |
| Pronoun alone or with subject | 25 | 0% | 100% |
| Ignore or enforce certificate and projects | 9 | 0% | 100% |
| Uncached or warm search, exact passage set | 25 | 96% | 96% |

The first four baselines intentionally lack information or capacity needed by the fixture. Their failures are design checks. They do not measure an improvement over a deployed model. The warm cache preserved the same retrieval output. Dense versus hybrid retrieval, reranking, chunk strategy, model routing and semantic verification require additional experiments.
