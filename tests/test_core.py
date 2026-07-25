from pathlib import Path

from autonomous_swe_agent import AgentConfig, AutonomousSWEAgent
from autonomous_swe_agent.checkpoints import SQLiteCheckpointStore
from autonomous_swe_agent.memory import ExecutionMemory
from autonomous_swe_agent.models import LocalFallbackBackend
from autonomous_swe_agent.routing import ModelRouter


def test_router_prefers_expected_models() -> None:
    router = ModelRouter()
    assert router.select("plan").provider == "gemini"
    assert router.select("code").provider in {"claude", "gpt-4.1"}
    assert router.select("review").model == "gpt-4.1"


def test_persistent_memory_and_checkpoints(tmp_path: Path) -> None:
    memory = ExecutionMemory(tmp_path / "memory")
    memory.append("run-1", "plan", {"hello": "world"})
    assert memory.recent(1)[0].payload == {"hello": "world"}

    store = SQLiteCheckpointStore(tmp_path / "checkpoints.sqlite3")
    store.save("run-1", "plan", {"status": "planned"})
    latest = store.latest("run-1")
    assert latest is not None
    assert latest.state["status"] == "planned"


def test_agent_runs_dry_run(tmp_path: Path) -> None:
    config = AgentConfig(
        workspace_root=tmp_path,
        state_dir=tmp_path / ".asae",
        github_token=None,
        github_repository=None,
        github_base_branch="main",
        dry_run=True,
        max_iterations=1,
        command_timeout_seconds=30,
        langsmith_project=None,
        langsmith_api_key=None,
    )
    agent = AutonomousSWEAgent(config, backend=LocalFallbackBackend())
    state = agent.run_issue_to_pr(issue_title="Fix sample bug", issue_body="The sample bug should be fixed.")
    assert state["status"] == "ready-for-pr"
    assert state["plan"]
    assert state["pr_url"] == "dry-run"
