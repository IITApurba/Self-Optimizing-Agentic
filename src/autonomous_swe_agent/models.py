from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ModelRoute:
    provider: str
    model: str
    stage: str
    rationale: str


class ModelBackend(Protocol):
    def complete(self, prompt: str, *, route: ModelRoute) -> str:
        raise NotImplementedError


class LocalFallbackBackend:
    """Deterministic backend used when provider credentials are unavailable."""

    def complete(self, prompt: str, *, route: ModelRoute) -> str:
        if route.stage == "plan":
            return (
                "1. Read the issue context\n"
                "2. Inspect the workspace and identify the smallest safe change\n"
                "3. Implement the change and add/update tests\n"
                "4. Run validation and prepare a review summary"
            )
        if route.stage == "code":
            return (
                "No live model backend is configured.\n"
                "Use the filesystem and terminal tools to make the requested change, then capture the diff and notes."
            )
        if route.stage == "review":
            return (
                "Review complete in dry-run mode.\n"
                "Confirm tests pass, the change is scoped, and the PR body explains the verification steps."
            )
        return prompt
