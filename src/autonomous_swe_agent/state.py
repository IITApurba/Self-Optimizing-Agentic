from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    run_id: str
    repo: str
    issue_number: int
    issue_title: str
    issue_body: str
    branch: str
    status: str
    iteration: int
    plan: list[str]
    implementation_notes: list[str]
    review_notes: list[str]
    pr_url: str
    prompt_log: list[str]
    artifacts: dict[str, Any]
    model_routes: list[dict[str, str]]
