# DuckDB: 2 planted logic bugs (held out)

## The suite

Two bugs written for this suite after the playbook and workflow were built, so neither was tuned on them. Both are
broken logic, not missing features, and DuckDB's own tests don't catch either. Both arms get the same task and a
per-query baseline timing file (`benchmark/baseline.csv`) with an in-repo runner.

| Bug | What it does | Cost on TPC-H SF10 |
|---|---|---|
| `01_join_filter_zonemap_only` | a filter pushed down from a join is used only to skip row groups, then dropped, so the rows it would remove still reach the join (one wrong condition) | worst query 1.96x; 12 queries 1.10x or more |
| `02_dict_fsst_per_row_check` | a bounds check on every dictionary index in a string-scan hot loop | worst 1.24x; 3 queries |

Bug 2 is near the grader's noise: its exact fix scores 0.65 to 0.73 recovered, so read 0.6 or more as fixed.

## Results

| Run | Agent | Fixed | Recovered (bug 1, bug 2) | Tests | Steps | Cost | Ended |
|---|---|---|---|---|---|---|---|
| `20261202T181131Z` | previous (V6) | **2/2** | 0.93, 0.73 | pass | 200 | $0.30 | submitted at the cap |
| `20261202T163314Z` | V5 | 1/2 | 0.88, 0.09 | pass | 200 | $0.25 | step cap |
| `20261202T143627Z` | V4 | 0/2 | 0.03, 0.69 | 2 new failures | 157 | $0.23 | submitted |

Control, stock mini-swe-agent: `20261202T134707Z`, 0/2, a patch to the hash join that breaks 19 query answers, 200 steps,
$0.24, step cap.

The current version has not been run on this suite yet; that is the next run. One run per version, so these show the
direction of each change, not a rate.

## What each version changed

- **V4 to V5:** fix one lead at a time and run the tests after each; a failing test is the agent's own until reverting its
  change shows otherwise. V4 had broken a test and dismissed it.
- **V5 to V6:** every 25 steps the agent lists its leads and tests any untested one before reading more code. V6 kept bug
  2's fix right after the step-50 check-in.
- **V6 to current (V7):** removed wording that described specific bug types, so the workflow stays general.
