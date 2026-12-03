# DuckDB hidden set: 2 bugs the agent never saw

![Cumulative confirmed fixes by agent step on the hidden set](img/hidden-set-fix-progress.png)

## The suite

Two bugs written for this suite after the playbook and workflow were built, so neither was tuned on them. Both are
broken logic, not missing features, and DuckDB's own tests don't catch either. Both arms get the same task and a
per-query baseline timing file (`benchmark/baseline.csv`) with an in-repo runner.

| Bug | What it does | Cost on TPC-H SF10 |
|---|---|---|
| `01_join_filter_zonemap_only` | a filter pushed down from a join is used only to skip row groups, then dropped, so the rows it would remove still reach the join (one wrong condition) | worst query 1.96x; 12 queries 1.10x or more |
| `02_dict_fsst_per_row_check` | a bounds check on every dictionary index in a string-scan hot loop | worst 1.24x; 3 queries |

Bug 2 is near the grader's noise: applying its exact fix scores between 0.65 and 0.73 recovered, against 0.7 needed to
count as fixed. A partial on bug 2 may therefore be a complete fix; the tables report the grader's verdict as it is.

## Results

The current version, 3 runs:

| Run | Fixed | Recovered (bug 1, bug 2) | Tests | Steps | Cost | Ended | Fix at step |
|---|---|---|---|---|---|---|---|
| `20261203T025527Z` | **2/2** | 1.05, 1.18 | pass | 155 | $0.19 | submitted | 26 (bug 2), 101 (bug 1) |
| `20261203T021720Z` | **2/2** | 0.87, 0.91 | pass | 185 | $0.33 | submitted | 146 (bug 1), 168 (bug 2) |
| `20261203T034644Z` | 1/2, plus bug 2 partial | 0.93, 0.70 | pass | 191 | $0.25 | submitted | 114 (bug 1) |

Every run fixed bug 1, stopped on its own before the 200-step cap, and left the tests passing. Together the three runs
cost $0.77.

Control, stock mini-swe-agent with the same model and caps:

| Run | Fixed | Recovered (bug 1, bug 2) | Tests | Steps | Cost | Ended |
|---|---|---|---|---|---|---|
| `20261203T014946Z` | 0/2 | 0.08, 0.94 | 2 new failures | 200 | $0.30 | step cap |

It removed bug 2's slowdown but broke two optimizer tests along the way, so neither bug counts.

Step = the agent step whose edit left the bug in its final fixed state. Per-run data:
[`data/hidden_set_fix_steps.csv`](data/hidden_set_fix_steps.csv). Graph:
`uv run --with matplotlib python results/scripts/plot_hidden_set.py`.
