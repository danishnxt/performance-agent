"""Cumulative confirmed fixes by agent step on the October DuckDB suite.

Usage: uv run --with matplotlib python results/scripts/plot_fix_progress.py
Reads results/data/october_fix_steps.csv, writes results/img/duckdb-fix-progress.png.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

RESULTS = Path(__file__).resolve().parent.parent
COLORS = {"perf V7 (current)": "#6b3fd4", "perf": "#1baf7a", "perf V6": "#1baf7a", "perf, fresh look on": "#2a78d6",
          "perf + domain guide": "#eda100", "plain": "#eb6834"}
OFFSET = {"perf V7 (current)": 0.2, "perf": 0.13, "perf V6": 0.1, "perf, fresh look on": 0, "perf + domain guide": -0.13, "plain": 0}
INK, MUTED, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

runs = list(csv.DictReader((RESULTS / "data" / "october_fix_steps.csv").open()))
perf = [r for r in runs if r["arm"] == "perf"]
all3 = [r for r in perf if all(r[k] for k in ("join_step", "q06_step", "q19_step"))]

fig, ax = plt.subplots(figsize=(11, 6.6), dpi=160)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
for setup in COLORS:
    group = [r for r in runs if r["setup"] == setup]
    for i, r in enumerate(group):
        off = (i - (len(group) - 1) / 2) * (0.022 if len(group) > 4 else 0.035) + OFFSET[setup]
        fixes = sorted(int(r[k]) for k in ("join_step", "q06_step", "q19_step") if r[k])
        end, golden, current = int(r["end_step"]), r["harness"] == "golden", setup.endswith("(current)")
        ys = [y + off for y in [0, *range(1, len(fixes) + 1), len(fixes)]]
        ax.plot([0, *fixes, end], ys, drawstyle="steps-post", color=COLORS[setup], ls="-" if golden else (0, (4, 2)),
                lw=3.0 if current else 2.0 if golden else 1.5, alpha=1 if golden else 0.85, solid_capstyle="butt")
        submitted = r["ended"] == "submitted"
        ax.plot([end], [ys[-1]], marker="o" if submitted else "X", ms=8 if submitted else 9, color=COLORS[setup],
                mec=BG, mew=1.5, ls="none", zorder=5)

ax.set_xlim(0, 205)
ax.set_ylim(-0.25, 3.35)
ax.set_xticks(range(0, 201, 25))
ax.set_yticks([0, 1, 2, 3])
ax.set_xlabel("Agent step", color=MUTED)
ax.set_ylabel("Cumulative confirmed bug fixes (of 3)", color=MUTED)
ax.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(GRID)
ax.tick_params(colors=MUTED)
ax.axvline(200, color=MUTED, lw=0.8, ls=":")
ax.text(199, 3.33, "200-step cap", ha="right", va="top", color=MUTED, fontsize=9)

def count(s):
    return sum(r["setup"] == s or (s == "perf" and r["setup"] == "perf V6") for r in runs)
labels = {"perf V7 (current)": "performance-agent, current version", "perf": "performance-agent, earlier versions", "perf, fresh look on": "earlier versions with a fresh-look reviewer",
          "perf + domain guide": "earlier versions with a domain guide", "plain": "stock mini-swe-agent (control)"}
handles = [Line2D([], [], color=COLORS[s], lw=3 if s.endswith("(current)") else 2, label=f"{labels[s]}: {count(s)} run{'s' * (count(s) > 1)}")
           for s in COLORS if count(s) and s != "perf V6"]
handles += [Line2D([], [], color=MUTED, lw=1.5, ls=(0, (4, 2)), label="older harness"),
            Line2D([], [], color=MUTED, marker="o", ls="none", label="ended: submitted"),
            Line2D([], [], color=MUTED, marker="X", ls="none", label="ended: hit 200-step cap")]
ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 0.93), frameon=False, fontsize=9.5, labelcolor=INK)

fig.suptitle(f"performance-agent fixed all 3 DuckDB regressions in {len(all3)} of {len(perf)} runs, each for under $0.30",
             x=0.065, ha="left", fontsize=12.5, color=INK, y=0.975)
cap = ("DuckDB with 3 planted performance bugs, deepseek-v4.1-flash, $3 and 200-step cap. A fix counts when the final patch "
       "removes the bug's slowdown.\nLines are nudged up or down so overlapping runs stay visible. Per-run data: "
       "results/data/october_fix_steps.csv.")
fig.text(0.065, 0.015, cap, ha="left", va="bottom", fontsize=8.3, color=MUTED, linespacing=1.5)
fig.subplots_adjust(left=0.065, right=0.975, top=0.915, bottom=0.17)
fig.savefig(RESULTS / "img" / "duckdb-fix-progress.png", facecolor=BG)
