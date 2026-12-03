# Results

performance-agent with `deepseek-v4.1-flash`, $3 and 200-step cap per run.

| Suite | Bugs | Current version | All performance-agent runs |
|---|---|---|---|
| [DuckDB, planted performance bugs](duckdb-october.md) | 3 | 3/3 in 136 steps, $0.14 (1 run) | all 3 fixed in 11 of 14 runs; each under $0.30 |
| [DuckDB hidden set: bugs the agent never saw](duckdb-logic1.md) | 2 | 2/2 in 2 of 3 runs; best 155 steps, $0.19 | same (3 runs, all the current version) |

- [method.md](method.md): setup, sandbox, how fixes are graded, what is reported.
- [failed.md](failed.md): runs left out (harness faults, stopped runs, smoke tests, contaminated runs), each with its reason.
- `data/`, `scripts/`, `img/`: per-run data and the scripts that draw the graphs.

Raw runs (trajectories, patches, configs, grades) are in the eval harness repository.
