# How runs are made and graded

## Setup

- **Model:** `deepseek/deepseek-v4.1-flash` through OpenRouter, pinned to one provider (deepinfra) with fallbacks off.
- **Caps:** $3 and 200 agent steps per run. A step is one model call and the command it runs.
- **Agent:** performance-agent from this repository at a recorded commit, with the `database_tpch` playbook. Each run saves
  the exact rendered config.
- **Control:** stock mini-swe-agent with the same model, caps, task and sandbox. Run once per suite, to show the bugs are
  not trivially found; later runs are performance-agent only.
- **Fresh start:** every run gets a fresh copy of a read-only, pre-built golden of the target, deleted afterwards. Source
  timestamps are flattened so file dates do not point at the bugs.
- **Sandbox:** every agent command runs under macOS `sandbox-exec`: no network, no reads of the home directory or temp
  folders, writes only inside the run's copy. A per-run isolation check reads the trajectory afterwards. Runs that tried to
  look outside (for example `find /`) are marked `blocked`: the sandbox denied it, and they are graded normally.

## Grading

No model grades anything. The harness rebuilds each run's final patch on a fresh golden and times the TPC-H SF10 queries
each bug slows, against the planted build and a reference build with the bug undone, alternating builds over several
rounds. Per bug:

recovered = log(planted / patched) / log(planted / reference), over the geometric mean of that bug's queries.

A bug is **fixed** at 0.7 or more recovered, if every query answer is still right and no nearby unit test fails that
passes on the reference build. A fix counts by what it does, not how it is written; the grade notes when a file ends
exactly as DuckDB's original code. Step numbers for each fix are read from the trajectory: the step whose edit left the
bug in its final fixed state.

The noise between two separately built binaries on this machine is about 3% for the whole suite and up to 8% per query,
so slowdowns smaller than that are not findings and the grader is not trusted below about 1.2x.

## Comparing runs

Runs are compared on bugs fixed, steps used and cost. Wall time is not a metric: it depends on build times and machine
load, not on the agent.

Results with one run per version show the direction of a change, not a rate.

## What is reported

A run is reported if it ran to the end (submitted or hit a cap) on a reported suite with the sandbox on and was graded.
Everything else is listed with its reason in [failed.md](failed.md).
