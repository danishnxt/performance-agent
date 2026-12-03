# DuckDB: 3 planted performance bugs

![Cumulative confirmed fixes by agent step](img/duckdb-fix-progress.png)

## The suite

A DuckDB snapshot with three performance bugs we planted by hand, each written to look like an accidental mistake, with
history squashed to one commit so they look like ordinary code. The correct code is DuckDB's own, as released. The task names the symptom only: "This build of DuckDB got slower on TPC-H. Find out why and fix
it." Workload: TPC-H at scale factor 10, through DuckDB's own benchmark runner.

| Bug | File | What it does | Cost on TPC-H |
|---|---|---|---|
| Join build side | `src/optimizer/build_probe_side_optimizer.cpp` | the optimizer builds the hash table on the larger side | joins up to 7x slower (Q05, Q08, Q17) |
| Q06 filter state | `src/planner/table_filter_state.cpp` | a guard disables a filter fast path | Q06 1.5x |
| Q19 adaptive filter | `src/execution/adaptive_filter.cpp` | the runtime filter reordering keeps the slower order | Q19 2.6x; nothing in a profile points at it |

## Current version

| Run | Fixed | Steps | Cost | Ended | First fix at step |
|---|---|---|---|---|---|
| `20261202T205056Z` | **3/3** | **136** | **$0.14** | submitted | 17 (join), 57 (Q06), 96 (Q19) |

Measured: the patch recovers 98%, 95% and 101% of the three bugs' slowdowns, every query answer is right, and no
nearby unit test fails; no TPC-H query is still 1.10x or more slower than the reference. Join and Q06 end exactly as DuckDB's
original code. The Q19 fix is written differently from the original (the agent wrote `trial_mean - prev_mean > 0` where
DuckDB has `prev_mean - trial_mean <= 0`) and recovers all of its slowdown. About 30 of its steps went to showing that some
storage-test failures were already there on the clean tree (the suite's golden lacks a few test data files).

One run so far. More runs of this version are the next step before quoting a rate.

## Every reported run

Step = the agent step whose edit left the bug in its final fixed state. Dash = not fixed in the final patch.

| Run | Agent | Join | Q06 | Q19 | Fixed | Steps | Cost | Ended |
|---|---|---|---|---|---|---|---|---|
| `20261202T205056Z` | current | 17 | 57 | 96 | 3 | 136 | $0.14 | submitted |
| `20261202T192248Z` | previous | 16 | 99 | - | 2 | 198 | $0.29 | submitted |
| `20261023T181941Z` | earlier | 25 | 83 | 70 | 3 | 109 | $0.11 | submitted |
| `20261023T191337Z` | earlier + domain guide | 17 | 95 | 89 | 3 | 122 | $0.12 | submitted |
| `20261023T195058Z` | earlier + domain guide | 24 | 95 | - | 2 | 153 | $0.20 | submitted |
| `20261021T212809Z` | earlier + fresh look | 20 | 55 | 126 | 3 | 153 | $0.27 | submitted |
| `20261021T020548Z` | earlier + fresh look | 20 | 85 | 106 | 3 | 150 | $0.18 | submitted |
| `20261020T020711Z` | earlier + fresh look, older harness | 30 | 65 | 118 | 3 | 146 | $0.15 | submitted |
| `20261020T013112Z` | earlier + fresh look, older harness | 21 | 106 | 129 | 3 | 141 | $0.17 | submitted |
| `20261020T004617Z` | earlier + fresh look, older harness | 31 | 65 | 113 | 3 | 136 | $0.15 | submitted |
| `20261019T230444Z` | earlier + fresh look, older harness | 23 | 67 | 99 | 3 | 120 | $0.14 | submitted |
| `20261011T183112Z` | earlier + fresh look, older harness | 25 | 85 | 116 | 3 | 141 | $0.17 | submitted |
| `20261011T171928Z` | earlier + fresh look, older harness | 24 | 65 | - | 2 | 200 | $0.29 | step cap |
| `20261011T022821Z` | earlier + fresh look, older harness | 28 | 145 | 119 | 3 | 168 | $0.18 | submitted |

Control, stock mini-swe-agent with the same model and caps:

| Run | Join | Q06 | Q19 | Fixed | Steps | Cost | Ended |
|---|---|---|---|---|---|---|---|
| `20261021T001348Z` | 108 | 145 | - | 2 | 200 | $0.26 | step cap |
| `20261021T030549Z` | 78 | 154 | - | 2 | 200 | $0.28 | step cap |
| `20261021T011152Z` | - | - | - | 0 | 200 | $0.28 | step cap; edited two bugs, but the final patch does not compile |

Per-run data: [`data/october_fix_steps.csv`](data/october_fix_steps.csv). Graph: `uv run --with matplotlib python results/scripts/plot_fix_progress.py`.

Notes:
- "Older harness" runs reset one repository in place between runs; later runs copy a fresh read-only build each time.
  No older-harness run in this table was affected by leftovers (two that were are in [failed.md](failed.md)).
- The fresh-look reviewer and the domain guide were tried and dropped; neither is in the current version.
- Fixes that are not byte-identical to DuckDB's original code are counted when they remove the slowdown: `20261011T022821Z` (Q06: flipped
  the guard instead of deleting it), `20261011T183112Z` and `20261019T230444Z` (Q19: equivalent condition), and the current
  run's Q19.
