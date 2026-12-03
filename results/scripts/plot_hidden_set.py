"""Cumulative confirmed fixes by agent step on the hidden set (DuckDB, 2 bugs written after the agent was built).

Usage: uv run --with matplotlib python results/scripts/plot_hidden_set.py
Reads results/data/hidden_set_fix_steps.csv, writes results/img/hidden-set-fix-progress.png.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

RESULTS = Path(__file__).resolve().parent.parent
COLORS = {"perf V7 (current)": "#6b3fd4", "plain": "#eb6834"}
LABELS = {"perf V7 (current)": "performance-agent, current version", "plain": "stock mini-swe-agent (control)"}
INK, MUTED, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
STEPS = ("b1_step", "b2_step")

runs = list(csv.DictReader((RESULTS / "data" / "hidden_set_fix_steps.csv").open()))
perf = [r for r in runs if r["arm"] == "perf"]

fig, ax = plt.subplots(figsize=(11, 6.2), dpi=160)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
for setup in COLORS:
    group = [r for r in runs if r["setup"] == setup]
    for i, r in enumerate(group):
        off = (i - (len(group) - 1) / 2) * 0.04
        fixes = sorted(int(r[k]) for k in STEPS if r[k])
        end = int(r["end_step"])
        ys = [y + off for y in [0, *range(1, len(fixes) + 1), len(fixes)]]
        ax.plot([0, *fixes, end], ys, drawstyle="steps-post", color=COLORS[setup], lw=2.6, solid_capstyle="butt")
        done = r["ended"] == "submitted"
        ax.plot([end], [ys[-1]], marker="o" if done else "X", ms=8 if done else 9, color=COLORS[setup], mec=BG, mew=1.5,
                ls="none", zorder=5)

ax.set_xlim(0, 205)
ax.set_ylim(-0.2, 2.3)
ax.set_xticks(range(0, 201, 25))
ax.set_yticks([0, 1, 2])
ax.set_xlabel("Agent step", color=MUTED)
ax.set_ylabel("Cumulative confirmed bug fixes (of 2)", color=MUTED)
ax.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(GRID)
ax.tick_params(colors=MUTED)
ax.axvline(200, color=MUTED, lw=0.8, ls=":")
ax.text(199, 2.28, "200-step cap", ha="right", va="top", color=MUTED, fontsize=9)

def count(s):
    return sum(r["setup"] == s for r in runs)
handles = [Line2D([], [], color=COLORS[s], lw=2.6, label=f"{LABELS[s]}: {count(s)} run{'s' * (count(s) > 1)}") for s in COLORS]
handles += [Line2D([], [], color=MUTED, marker="o", ls="none", label="ended: submitted"),
            Line2D([], [], color=MUTED, marker="X", ls="none", label="ended: hit 200-step cap")]
ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 0.93), frameon=False, fontsize=9.5, labelcolor=INK)

both = sum(all(r[k] for k in STEPS) for r in perf)
fig.suptitle(f"Hidden set: performance-agent fixed both new bugs in {both} of {len(perf)} runs, each for under $0.35",
             x=0.065, ha="left", fontsize=12.5, color=INK, y=0.975)
cap = ("DuckDB with 2 bugs written after the agent was built, never used to develop it. deepseek-v4.1-flash, $3 and 200-step cap. "
       "A fix counts when the final patch\nremoves the bug's slowdown with tests passing. Run 20261203T034644Z's second bug is "
       "partial (just under the 0.7 needed). Data: results/data/hidden_set_fix_steps.csv.")
fig.text(0.065, 0.015, cap, ha="left", va="bottom", fontsize=8.3, color=MUTED, linespacing=1.5)
fig.subplots_adjust(left=0.065, right=0.975, top=0.915, bottom=0.17)
fig.savefig(RESULTS / "img" / "hidden-set-fix-progress.png", facecolor=BG)
