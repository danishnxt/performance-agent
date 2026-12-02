#!/usr/bin/env python3
"""Build a performance-agent config: mini.yaml with the SWE workflow replaced by perf/workflow.md.

Usage: build_config.py OUT.yaml [--playbook NAME]
  --playbook: folder in perf/playbooks/ for one kind of workload: its tools/ go on the agent's PATH, its PLAYBOOK.md
    into the prompt, and playbook.json says what the workload is (description, baseline timings file). Without one the agent gets the workflow only.
  Adds platform/<os>.md for the OS it runs on.
  --tools-dest: copy the playbook's tools there and put that copy on PATH, so PATH does not reveal this checkout
  --workdir, --scratch: tell the agent where the repository is and where to put scratch files
  --episode-steps N: clear the agent's context every N steps, carrying over a handoff note it writes
"""

import argparse
import json
import os
import platform
import shutil
from pathlib import Path

import yaml

PERF_DIR = Path(__file__).parent
CONFIG_DIR = PERF_DIR.parent

SYSTEM = "You are a performance engineer who can interact with a computer. You find and fix the causes of slow software, and you back every claim with a measurement."

SUBMIT = """## Finishing

When you are finished, leave the repository containing only your measured fixes, give your summary, then issue this command on its own: `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.
Do not combine it with any other command. <important>After this command, you cannot continue working on this task.</important>

"""


def raw(text: str) -> str:
    """Keep Markdown out of Jinja's way."""
    return "{% raw %}" + text.strip() + "{% endraw %}\n\n"


# Every 25 steps the agent is asked to act on leads it has named but not tested.
CHECKIN = (
    "\n{%- if n_model_calls % 25 == 0 %}\n\n"
    "Check-in (step {{ n_model_calls }}): list your leads in one line each, and for each whether a measurement has tested it. "
    "If any lead is untested, test it now with the smallest change that would show it, before reading more code."
    "{% endif %}\n"
)


def build(
    playbook: str | None = None,
    tools_dest: Path | None = None,
    workdir: Path | None = None,
    scratch: Path | None = None,
    fresh_look: bool = False,
    episode_steps: int = 0,
) -> dict:
    config = yaml.safe_load((CONFIG_DIR / "mini.yaml").read_text())
    template = config["agent"]["instance_template"]
    start = template.index("## Recommended Workflow")
    end = template.index("## Command Execution Rules")
    middle = raw((PERF_DIR / "workflow.md").read_text())
    if fresh_look:
        middle += "## Fresh looks\n\n" + raw((PERF_DIR / "fresh_look.md").read_text())
    if workdir:
        env = f"The repository is your current working directory, `{workdir}`. Every command starts there; do not search the machine for it."
        if scratch:
            env += f" Put scratch files in `{scratch}` (also `$TMPDIR`); `/tmp` is not available. There is no network access."
        middle = "## Environment\n\n" + raw(env) + middle
    os_guide = PERF_DIR / "platform" / f"{platform.system().lower()}.md"
    if os_guide.is_file():
        middle += "## Platform\n\n" + raw(os_guide.read_text())
    if playbook:
        book = PERF_DIR / "playbooks" / playbook
        middle += "## Tools\n\n" + raw((book / "PLAYBOOK.md").read_text())
        tools_dir = (book / "tools").resolve()
        if tools_dest:
            shutil.copytree(tools_dir, tools_dest, dirs_exist_ok=True)
            tools_dir = tools_dest.resolve()
        config["environment"]["env"]["PATH"] = f"{tools_dir}:{os.environ['PATH']}"
        meta = json.loads((book / "playbook.json").read_text())
        config["agent"]["fresh_look_project"], config["agent"]["fresh_look_baseline"] = (
            meta["description"],
            meta["baseline"],
        )
    config["agent"]["instance_template"] = template[:start] + middle + SUBMIT + template[end:]
    config["agent"]["system_template"] = SYSTEM
    config["model"]["observation_template"] = config["model"]["observation_template"].rstrip("\n") + CHECKIN
    config["agent"]["agent_class"] = "minisweagent.agents.perf.PerfAgent"
    if episode_steps:
        config["agent"]["episode_steps"] = episode_steps
    return config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--playbook")
    parser.add_argument("--tools-dest", type=Path)
    parser.add_argument("--workdir", type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--fresh-look", action="store_true")
    parser.add_argument("--episode-steps", type=int, default=0)
    args = parser.parse_args()
    args.out.write_text(
        yaml.safe_dump(
            build(args.playbook, args.tools_dest, args.workdir, args.scratch, args.fresh_look, args.episode_steps),
            sort_keys=False,
            allow_unicode=True,
            width=10_000,
        )
    )


if __name__ == "__main__":
    main()
