from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from typing import Any

from .checkpoints import SQLiteCheckpointStore
from .config import AgentConfig
from .memory import ExecutionMemory
from .models import LocalFallbackBackend, ModelBackend
from .routing import ModelRouter
from .state import AgentState
from .tools import FileSystemTool, GitHubClient, TerminalTool


@dataclass
class AgentRuntime:
    config: AgentConfig
    router: ModelRouter
    memory: ExecutionMemory
    checkpoints: SQLiteCheckpointStore
    filesystem: FileSystemTool
    terminal: TerminalTool
    github: GitHubClient | None
    backend: ModelBackend


class AutonomousSWEAgent:
    def __init__(self, config: AgentConfig, *, backend: ModelBackend | None = None) -> None:
        self.config = config
        self.runtime = AgentRuntime(
            config=config,
            router=ModelRouter(),
            memory=ExecutionMemory(config.state_dir / "memory"),
            checkpoints=SQLiteCheckpointStore(config.state_dir / "checkpoints.sqlite3"),
            filesystem=FileSystemTool(config.workspace_root),
            terminal=TerminalTool(config.workspace_root),
            github=GitHubClient(config.github_token, config.github_repository) if config.github_repository else None,
            backend=backend or LocalFallbackBackend(),
        )

    def run_issue_to_pr(
        self,
        *,
        issue_number: int | None = None,
        issue_title: str | None = None,
        issue_body: str | None = None,
        repo: str | None = None,
    ) -> AgentState:
        state: AgentState = {
            "run_id": uuid4().hex,
            "repo": repo or self.config.github_repository or "local/workspace",
            "issue_number": issue_number or 0,
            "issue_title": issue_title or "Untitled issue",
            "issue_body": issue_body or "",
            "status": "initialized",
            "iteration": 0,
            "plan": [],
            "implementation_notes": [],
            "review_notes": [],
            "prompt_log": [],
            "artifacts": {},
            "model_routes": [],
        }
        state = self.collect_issue_context(state)
        state = self.plan_issue(state)
        state = self.implement_issue(state)
        state = self.review_issue(state)
        state = self.publish_pr(state)
        return state

    def collect_issue_context(self, state: AgentState) -> AgentState:
        if self.runtime.github and state.get("issue_number"):
            issue = self.runtime.github.get_issue(int(state["issue_number"]))
            state["issue_title"] = issue.get("title", state.get("issue_title", "Untitled issue"))
            state["issue_body"] = issue.get("body") or state.get("issue_body", "")
        self._checkpoint(state, "issue-context")
        return state

    def plan_issue(self, state: AgentState) -> AgentState:
        route = self.runtime.router.select("plan", issue_text=self._issue_text(state))
        prompt = self._prompt("plan", state, route)
        response = self.runtime.backend.complete(prompt, route=route)
        state["plan"] = _normalize_plan(response)
        state["status"] = "planned"
        self._log(state, "plan", route, prompt, response)
        self._checkpoint(state, "plan")
        return state

    def implement_issue(self, state: AgentState) -> AgentState:
        route = self.runtime.router.select("code", issue_text=self._issue_text(state))
        prompt = self._prompt("code", state, route)
        response = self.runtime.backend.complete(prompt, route=route)
        state.setdefault("implementation_notes", []).append(response)
        state["status"] = "implemented"
        self._log(state, "code", route, prompt, response)
        self._checkpoint(state, "code")
        return state

    def review_issue(self, state: AgentState) -> AgentState:
        route = self.runtime.router.select("review", issue_text=self._issue_text(state))
        prompt = self._prompt("review", state, route)
        response = self.runtime.backend.complete(prompt, route=route)
        state.setdefault("review_notes", []).append(response)
        state["status"] = "reviewed"
        self._log(state, "review", route, prompt, response)
        self._checkpoint(state, "review")
        return state

    def publish_pr(self, state: AgentState) -> AgentState:
        branch = state.get("branch") or f"autonomous/{state['run_id'][:8]}"
        state["branch"] = branch
        title = state.get("issue_title", "Autonomous PR")
        body = self._build_pr_body(state)
        state["artifacts"]["pr_body"] = body
        if self.runtime.github and not self.config.dry_run:
            pr = self.runtime.github.create_pull_request(
                title=title,
                body=body,
                head=branch,
                base=self.config.github_base_branch,
            )
            state["pr_url"] = pr.get("html_url", "")
            state["status"] = "pr-created"
        else:
            state["pr_url"] = "dry-run"
            state["status"] = "ready-for-pr"
        self._checkpoint(state, "publish")
        return state

    def _issue_text(self, state: AgentState) -> str:
        return f"{state.get('issue_title', '')}\n\n{state.get('issue_body', '')}".strip()

    def _prompt(self, stage: str, state: AgentState, route: Any) -> str:
        tree = self.runtime.filesystem.tree(depth=2)
        prompt = (
            f"Stage: {stage}\n"
            f"Route: {route.provider}/{route.model}\n"
            f"Repo: {state.get('repo')}\n"
            f"Issue: {state.get('issue_title')}\n"
            f"Body: {state.get('issue_body')}\n"
            f"Plan: {state.get('plan')}\n"
            f"Workspace:\n{tree}"
        )
        state.setdefault("prompt_log", []).append(prompt)
        state.setdefault("model_routes", []).append({"stage": stage, "provider": route.provider, "model": route.model})
        return prompt

    def _build_pr_body(self, state: AgentState) -> str:
        plan = "\n".join(f"- {item}" for item in state.get("plan", [])) or "- No generated plan available"
        implementation = "\n".join(f"- {item}" for item in state.get("implementation_notes", [])) or "- No implementation notes available"
        review = "\n".join(f"- {item}" for item in state.get("review_notes", [])) or "- No review notes available"
        return (
            f"## Summary\n{state.get('issue_title', 'Autonomous PR')}\n\n"
            f"## Plan\n{plan}\n\n"
            f"## Implementation Notes\n{implementation}\n\n"
            f"## Review Notes\n{review}\n"
        )

    def _log(self, state: AgentState, stage: str, route: Any, prompt: str, response: str) -> None:
        self.runtime.memory.append(
            state["run_id"],
            stage,
            {
                "stage": stage,
                "route": {"provider": route.provider, "model": route.model},
                "prompt": prompt,
                "response": response,
                "status": state.get("status"),
            },
        )

    def _checkpoint(self, state: AgentState, stage: str) -> None:
        self.runtime.checkpoints.save(state["run_id"], stage, dict(state))


def build_langgraph_workflow(runtime: AgentRuntime):
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError:
        return None

    graph = StateGraph(AgentState)
    graph.add_node("collect", lambda state: runtime_agent_collect(runtime, state))
    graph.add_node("plan", lambda state: runtime_agent_plan(runtime, state))
    graph.add_node("code", lambda state: runtime_agent_code(runtime, state))
    graph.add_node("review", lambda state: runtime_agent_review(runtime, state))
    graph.add_node("publish", lambda state: runtime_agent_publish(runtime, state))
    graph.add_edge(START, "collect")
    graph.add_edge("collect", "plan")
    graph.add_edge("plan", "code")
    graph.add_edge("code", "review")
    graph.add_edge("review", "publish")
    graph.add_edge("publish", END)
    return graph.compile()


def runtime_agent_collect(runtime: AgentRuntime, state: AgentState) -> AgentState:
    agent = AutonomousSWEAgent(runtime.config, backend=runtime.backend)
    agent.runtime = runtime
    return agent.collect_issue_context(state)


def runtime_agent_plan(runtime: AgentRuntime, state: AgentState) -> AgentState:
    agent = AutonomousSWEAgent(runtime.config, backend=runtime.backend)
    agent.runtime = runtime
    return agent.plan_issue(state)


def runtime_agent_code(runtime: AgentRuntime, state: AgentState) -> AgentState:
    agent = AutonomousSWEAgent(runtime.config, backend=runtime.backend)
    agent.runtime = runtime
    return agent.implement_issue(state)


def runtime_agent_review(runtime: AgentRuntime, state: AgentState) -> AgentState:
    agent = AutonomousSWEAgent(runtime.config, backend=runtime.backend)
    agent.runtime = runtime
    return agent.review_issue(state)


def runtime_agent_publish(runtime: AgentRuntime, state: AgentState) -> AgentState:
    agent = AutonomousSWEAgent(runtime.config, backend=runtime.backend)
    agent.runtime = runtime
    return agent.publish_pr(state)


def _normalize_plan(response: str) -> list[str]:
    items: list[str] = []
    for line in response.splitlines():
        cleaned = line.strip().lstrip("-*").strip()
        if cleaned:
            items.append(cleaned)
    return items or [response.strip()]
