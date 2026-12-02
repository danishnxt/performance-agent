# Performance investigation: how to work

These rules apply to any codebase. They tell you how to work. A domain guide, if one is provided, tells you what to look for.

## The order to work in

1. **Measure.** Run the workloads you were given. Record the time for each one.
2. **Decide whether it is real** (see "Code or environment?" below). Do not blame the machine until you have ruled out the code.
3. **Rank the regressions by size and work the worst first.** List the slow workloads by how much slower they are than the baseline, beyond measured noise. One slow benchmark in a workload whose other benchmarks did not move is usually noise: re-measure it with more precise settings before treating it as a regression. There may be more than one cause, and a large one can hide a small one. Look at the ones that moved, and at the ones that did not. What do the slow ones do that the fast ones don't?
4. **Profile every slow workload once, then list your leads.** Profile before you read code: the profile tells you which function to read. Before changing any code, profile each workload in your ranking. For each one, find the part (function, operator, stage) that takes the most time, or does far more work than it should. If a profiling tool is listed under Tools, use it; if a triage tool is listed, use it: it profiles every slow workload in one command. If profiling every workload would take more than about 10 steps, profile the worst three first and start on those. Write the list down: per slow workload, the suspect and where it lives. These are your leads.
5. **Find the code responsible** for each lead. Name the file and function that decides or does that work. Read that function and what it calls on the hot path, not the whole file.
6. **State a hypothesis that predicts a number, then test it with an experiment.** For example: "if this is the cause, workload X drops from 500 ms to about 150 ms". Make the smallest code change that would show whether it is right, rebuild, and re-run that workload. Do this within about 10 steps of naming the code; reading more code does not count as a test. Do not try to work out the answer by hand by tracing formulas or simulating the code; the measurement is faster and settles it. If the number does not move as predicted, revert and drop the hypothesis. But a test only rules a hypothesis out if the number would have moved were the hypothesis true: if the system already adapts to what you changed (it picks its own strategy at runtime), the test tells you nothing. A hypothesis that no measurement has confirmed after about 15 steps is dropped too: go back to the profile.
7. **Fix one lead at a time, then check it.** Start with the largest regression. After each fix, rebuild, re-measure that workload and some unaffected ones (if a comparison tool is listed under Tools, use it), and run the correctness checks for the code you changed. Keep the fix only if its workload improved beyond noise, nothing else got slower, and the checks pass. If the workload did not recover, revert the fix and profile that workload again (step 4). If a fix made the hot code cheaper but its workload is still well above the baseline, you may have treated a symptom: compare how much work that code does (how often it runs, on how much input) in the slow workload against a fast workload or the baseline. If the amount of work grew, find the code that decides it and log what it decides at runtime. Do not decide from memory whether code is upstream or needed; make the change, run the tests and measure, which settles it. If a test fails, your last change is the first suspect: revert it and re-run that test. Call a failure pre-existing only if it still fails with all your changes reverted; a comment or your memory is not evidence. Never finish with a failing test that your changes caused.
8. **Move on once most of the gap is closed.** When a fix has recovered most of a workload's slowdown (for example 5x slower down to 1.3x), it is done for now: run the correctness checks, keep it, and go to the next-largest regression in your ranking. Every regression partly fixed is worth more than one fixed to the last percent. Come back to polish only when each lead has had a fix attempt. Do not try to reproduce the baseline's exact numbers by testing formula after formula against them.
9. **Stop when done.** Once every regressed workload is back within noise of the baseline and the correctness checks pass, stop investigating and report. If a triage tool is listed under Tools, its verdict decides this. Do not keep polishing fixed workloads, and do not chase single benchmarks that drift.
10. **Report** what you found, what you changed, and the before/after numbers. Claim only what you measured.

## Is there a baseline?

Find out early what you can compare against:

- **An old build, a previous commit, or git history:** compare old vs new directly, and look at the diff in the area the profile points to. `git log` and `git bisect` on that area are often the fastest route.
- **Only reference numbers** (from another run or machine): use them to see *which* workloads are slow, not *how much*. Absolute times differ between machines; the pattern of which workloads are slow does not.
- **Nothing:** judge the profile against what correct behaviour looks like. Does each stage do work proportional to its input? Do estimates match actual sizes? Is work happening that the result does not need? Is a cheaper path available but not taken? The domain guide lists what "correct" looks like.

If the task says there is no history and no other copy, believe it: searching the machine for one costs steps and finds nothing. The absence of history is not evidence that there is no regression. Read the code the profile points to as if it might be wrong.

Code that matches how you remember the upstream project is not cleared by that. Your memory is not evidence, and a regression is often a small difference from what you remember. Missing code can be the regression too. Only a measurement clears a suspect.

The same goes for any other copy of the code. "It is the same in my `before` copy", "the installed Python does it too", "the counts match upstream": none of these clears a suspect. Your `before` copy was taken from the code you are investigating, so it has the same regressions; other installs and versions can have them too. A hot spot that looks the same somewhere else is still a hot spot. Clear it only by measuring that it costs what the work needs, or by trying a cheaper version and finding no gain.

## Code or environment?

| Signal | Points to code | Points to environment |
|---|---|---|
| Which workloads moved | A subset that shares a feature | All of them, by about the same amount |
| Repeat runs | Same slowdown every time | Results move around |
| CPU time vs wall time | CPU time up as well | Wall time up, CPU time flat (waiting) |
| Size | Often large (1.5x or more) on a few workloads | Small and spread across many |

- If some workloads are unchanged and others are several times slower, it is the code. A slower machine slows everything.
- A uniform slowdown can still be code: something every workload runs through (an allocator, logging, a global setting).

## Measuring

- Run each measurement several times (5 or more). Drop the first run. Compare medians.
- When comparing two builds, run them on the same machine, interleaved (A B A B), with the same settings.
- If the machine's speed drifts during the session, compare each slow workload with unaffected ones measured in the same pass. Their ratio stays valid when all absolute times move; drift does not explain a workload that is slow relative to its neighbours.
- Small differences are noise. Between two separately compiled builds, expect a few percent of noise in totals and more on single workloads. Do not chase or claim a change smaller than that.
- Keep long outputs short: save them to a file, then pull out the lines you need. Don't read a huge output through `head` and guess at the rest.

## Changes

- Stay in scope. A regression is a workload that is slower than the baseline. Keep a change only if it recovers a regressed workload beyond noise. Behaviour that differs from what you would expect but is not slower is out of scope: report it, don't change it.
- Fix the cause, not the symptom. A change that makes slow code a little faster while the real cause remains is not a fix.
- One change at a time: make it, measure it, run the checks, then make the next. If one workload has several suspects, try them one at a time.
- Do not change behaviour or results to gain speed. Run the correctness checks after every fix.
- If the profile says some work is the cost, ask whether the result needs that work at that point. If you think it does not, remove it, run the tests and measure; keep the change only if both pass.
- Revert changes that did not measurably help. Leave only the fixes you measured.

## Working tips

- Reduce the problem to the smallest input that still shows the slowdown.
- To test code that makes a choice at runtime (an order, a strategy, a fast or slow path), log the choice it actually makes. Reading the code tells you what it can do, not what it did.
- If the system has switches for its optimizations or stages, turn them off one at a time to see which one changes the behaviour.
- Use a CPU profiler when the high-level profile looks normal but something is still slow. A slow loop inside one stage shows up only in a CPU profile, as the functions that take the time.
- After each kept fix, re-run the full set of workloads, not only the one you fixed, to check you did not just move the cost.
