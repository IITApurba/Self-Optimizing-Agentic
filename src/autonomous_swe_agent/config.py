from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class AgentConfig:
    workspace_root: Path
    state_dir: Path
    github_token: str | None
    github_repository: str | None
    github_base_branch: str
    dry_run: bool
    max_iterations: int
    command_timeout_seconds: int
    langsmith_project: str | None
    langsmith_api_key: str | None

    @classmethod
    def from_env(cls, workspace_root: str | Path | None = None) -> "AgentConfig":
        root = Path(workspace_root or Path.cwd()).resolve()
        state_dir = Path(os.getenv("AUTONOMOUS_AGENT_STATE_DIR", root / ".asae"))
        return cls(
            workspace_root=root,
            state_dir=state_dir.resolve() if not state_dir.is_absolute() else state_dir,
            github_token=os.getenv("GITHUB_TOKEN") or None,
            github_repository=os.getenv("GITHUB_REPOSITORY") or None,
            github_base_branch=os.getenv("GITHUB_BASE_BRANCH", "main"),
            dry_run=os.getenv("AUTONOMOUS_AGENT_DRY_RUN", "true").lower() in {"1", "true", "yes", "on"},
            max_iterations=int(os.getenv("AUTONOMOUS_AGENT_MAX_ITERATIONS", "3")),
            command_timeout_seconds=int(os.getenv("AUTONOMOUS_AGENT_COMMAND_TIMEOUT", "120")),
            langsmith_project=os.getenv("LANGSMITH_PROJECT") or None,
            langsmith_api_key=os.getenv("LANGSMITH_API_KEY") or None,
        )
