from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

from .config import AgentConfig


@dataclass(frozen=True)
class TraceMetadata:
    project: str | None
    run_name: str
    tags: tuple[str, ...]
    metadata: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_trace_metadata(config: AgentConfig, *, run_name: str, stage: str) -> TraceMetadata:
    tags = ("autonomous-swe-agent", stage)
    metadata = {
        "workspace_root": str(config.workspace_root),
        "state_dir": str(config.state_dir),
        "dry_run": config.dry_run,
    }
    return TraceMetadata(project=config.langsmith_project, run_name=run_name, tags=tags, metadata=metadata)
