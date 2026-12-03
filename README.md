# performance-agent

**An agent that finds and fixes performance bugs in compiled code the way a performance engineer does: it measures,
profiles, forms a hypothesis, tests it, and keeps only fixes that a measurement backs up.** It is built for small, cheap
models, so it can run unattended across whole codebases.

A fork of [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) that adds a performance workflow, playbooks of
profiling tools for each kind of workload, and a sandbox.

## Results

On a DuckDB build with three performance bugs planted in it, the current version fixed **all 3 in 136
steps, for $0.14**, using `deepseek-v4.1-flash`, then stopped on its own.

- **Reliable across versions.** 11 of 14 performance-agent runs fixed all 3 bugs, each cost under $0.30, and every one
  fixed the first bug by step 31.
- **Finds what a profiler can't point at.** One bug is a bad runtime decision whose cost shows up elsewhere. Stock
  mini-swe-agent with the same model never fixed it.

![Cumulative confirmed DuckDB fixes by agent step](results/img/duckdb-fix-progress.png)

The three bugs:
- **Join build side:** the optimizer builds the hash table on the larger side of a join (joins up to 7x slower).
- **Q06 filter state:** a wrong guard turns off a fast path for scan filters (Q06 1.5x slower).
- **Q19 adaptive filter:** the runtime filter reordering keeps the slower order (Q19 2.6x slower); nothing in a profile
  points at it.

### Hidden set

We built the agent against the three bugs above. To check it isn't tuned to them, we then tested it on two new DuckDB
bugs, written after the agent was built, that it never saw during development.

- **The current version fixed both in 2 of 3 runs**, the best in 155 steps for $0.19. The third run fixed one and got
  most of the way on the other (graded partial, just under the bar). Every run stopped on its own with the tests passing.
- **Stock mini-swe-agent fixed neither:** it removed one slowdown but broke two tests doing it.

![Cumulative confirmed fixes on the hidden set by agent step](results/img/hidden-set-fix-progress.png)

The two bugs:
- **Join filter:** a filter passed down from a join is used only to skip blocks of rows and then dropped, so the rows it
  should remove still reach the join (worst query 1.96x slower).
- **Per-row check:** a bounds check runs on every row in the loop that reads compressed strings (worst query 1.24x
  slower).

Every run, how each fix is graded (by measurement, not by a model), and the runs left out and why:
[results/](results/README.md).

## How it works

- **Workflow** ([`workflow.md`](src/minisweagent/config/perf/workflow.md)): a performance engineer's order of work. Measure
  against a baseline, rank what is slow beyond noise, profile, test one lead at a time with the tests run after each fix,
  and keep only what a measurement backs up.
- **Playbooks** ([`playbooks/`](src/minisweagent/config/perf/playbooks)): the tools and notes for one kind of workload,
  picked per task. The workflow stays the same; a playbook can be written for any kind of workload you want to run. The
  first one is [`database_tpch`](#playbook-database_tpch).
- **Pacing:** every command result shows the step count against the limit, and every 25 steps the agent must test any lead
  it has named but not measured.
- **Episodes** ([`perf.py`](src/minisweagent/agents/perf.py), optional): every N steps the agent writes a handoff note, its
  context is cleared, and a new session starts from the note.
- **Sandbox** ([`sandboxed_local.py`](src/minisweagent/environments/sandboxed_local.py)): each command runs under a macOS
  `sandbox-exec` profile that blocks the network and everything outside the working copy, so the agent can't copy an
  answer instead of finding it.

### Playbook: `database_tpch`

For an analytical SQL database on TPC-H (written for DuckDB). The tools go on the agent's PATH, and
[`PLAYBOOK.md`](src/minisweagent/config/perf/playbooks/database_tpch/PLAYBOOK.md) is added to its prompt.

| Tool | What it answers | How |
|---|---|---|
| [`perf-profile`](src/minisweagent/config/perf/playbooks/database_tpch/tools/perf-profile) | Which operator in this query takes the time, and did the optimizer guess row counts wrong? | Runs the query once with DuckDB's JSON profiling. Prints one row per operator: time share, CPU seconds, actual and estimated rows. Joins also get their build-side and probe-side row counts. |
| [`perf-sample`](src/minisweagent/config/perf/playbooks/database_tpch/tools/perf-sample) | Which functions does the CPU time go to? | Samples the CPU while the query runs over and over, then ranks functions by their own time and by the time spent in everything they call. Uses `sample` on macOS and `perf` on Linux. `--compare SLOW FAST` lists the functions whose share differs most between two queries. |
| [`perf-compare`](src/minisweagent/config/perf/playbooks/database_tpch/tools/perf-compare) | Is my change faster, slower, or within noise? | Runs two benchmark-runner builds in alternation over TPC-H at scale factor 10. For each query it prints the median time and a verdict against the noise floor (±8% per query, ±3% for the whole suite). |

**Adding a playbook** for another kind of workload (a compiler, a JavaScript engine, a storage engine): make a folder
`playbooks/NAME/` with `tools/` (executables for the agent's PATH), `PLAYBOOK.md` (how to build, run and use the tools)
and `playbook.json` (a one-line description of the workload and the path of its baseline timings file), then pass
`--playbook NAME`.

## Use it

```sh
pip install -e .
python src/minisweagent/config/perf/build_config.py perf.yaml --playbook database_tpch
mini -c perf.yaml --model deepseek/deepseek-v4.1-flash --model-class openrouter \
  --task "This build of DuckDB got slower on TPC-H. Find out why and fix it."
```

- `--playbook NAME` puts `perf/playbooks/NAME/tools` on the agent's PATH and its `PLAYBOOK.md` in the prompt. Without it
  the agent gets the workflow only.
- `--episode-steps N` turns on episodes.
- To sandbox commands (macOS), add `-c environment.environment_class=minisweagent.environments.sandboxed_local.SandboxedLocalEnvironment -c environment.profile=YOUR.sb`.

Everything else (models, environments, configs): [mini-swe-agent docs](https://mini-swe-agent.com/latest/).

## Credit and license

Built on [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) by the SWE-bench / SWE-agent team. MIT licensed, as
is the original; see [LICENSE.md](LICENSE.md).
