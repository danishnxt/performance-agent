# Runs not in the results

Every DuckDB run is kept in the eval harness (`perfagent-results/runs/`, listed in its `INDEX.md`). These are the ones the
results leave out, and why. None of them is a run that finished cleanly on a reported suite and was then dropped.

## Harness or tool faults

| Run | What happened |
|---|---|
| `20261020T213126Z`, `20261020T213147Z`, `20261020T230033Z`, `20261020T230248Z` | Harness bring-up for the copy-per-run setup: no trajectory, or never reached the agent. |
| `20261019T234234Z` | Aborted at step 16, before any edit. |
| `20261008T154928Z`, `20261020T205455Z` | Did not finish (no final status; 157 and 145 steps). |

## Stopped by us

| Run | What happened |
|---|---|
| `20261021T225235Z` (54 steps), `20261023T185011Z` (112 steps) | Stopped by the user mid-run. |
| `20261006T155307Z`, `20261006T161031Z`, `20261006T171647Z`, `20261006T203015Z`, `20261006T204506Z`, `20261007T193632Z` | Interrupted by us (recorded as `EOFError`, which is how an interrupt shows up) while tools were being developed. |
| `20261006T161301Z` | Ended at step 30 with no final status, during tool development. |

## Smoke tests

| Run | What happened |
|---|---|
| `20261020T225951Z`, `20261020T230308Z`, `20261020T230438Z` | 3-step checks that the harness starts an agent. |
| `20261021T210306Z` | 40-step check of a harness change. |

## Contaminated

| Run | What happened |
|---|---|
| `20261011T191650Z`, `20261011T194231Z` | On the older harness, which reset one repository in place, both ran `git fsck`, found a dangling commit holding an earlier run's fixes, and copied it. Not the agent's own work. This is why every run now starts from a fresh read-only copy. |

## Earlier setups

| Run | Why left out |
|---|---|
| `qwen_vanilla_01`, `20261003T051103Z`, `20261006T134343Z`, `20261006T135049Z` | Another model (Qwen 3.5 35B), before the sandbox. |
| `20261006T174853Z` | An earlier version of the DuckDB snapshot (start `e23454e72f`), with different planted bugs. |

Runs on targets that are not reported here are also kept in the harness, listed in its `INDEX.md`.
