import importlib.util
from pathlib import Path

import pytest

from minisweagent import package_dir

PERF = Path(package_dir) / "config" / "perf"
spec = importlib.util.spec_from_file_location("build_config", PERF / "build_config.py")
build_config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_config)


@pytest.mark.parametrize("playbook", [p.name for p in (PERF / "playbooks").iterdir() if p.is_dir()])
def test_playbook_builds_complete_config(playbook, tmp_path):
    book = PERF / "playbooks" / playbook
    config = build_config.build(
        playbook, tools_dest=tmp_path / "tools", workdir=Path("/repo"), scratch=Path("/scratch")
    )
    prompt = config["agent"]["instance_template"]
    assert (book / "PLAYBOOK.md").read_text().strip() in prompt
    assert (PERF / "workflow.md").read_text().strip() in prompt
    assert "## Recommended Workflow" not in prompt and "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" in prompt
    assert config["environment"]["env"]["PATH"].startswith(f"{(tmp_path / 'tools').resolve()}:")
    assert sorted(p.name for p in (tmp_path / "tools").iterdir()) == sorted(p.name for p in (book / "tools").iterdir())
    assert all(p.stat().st_mode & 0o111 for p in (tmp_path / "tools").iterdir())
    assert config["agent"]["fresh_look_project"] and config["agent"]["fresh_look_baseline"]
    assert config["agent"]["agent_class"] == "minisweagent.agents.perf.PerfAgent"


def test_no_playbook_gives_workflow_only():
    config = build_config.build(None)
    assert "## Tools" not in config["agent"]["instance_template"]
    assert "fresh_look_project" not in config["agent"]
    assert "Check-in (step" in config["model"]["observation_template"]
