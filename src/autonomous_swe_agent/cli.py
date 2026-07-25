from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import AgentConfig
from .workflow import AutonomousSWEAgent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="asae", description="Autonomous Software Engineering Agent")
    subcommands = parser.add_subparsers(dest="command", required=True)

    issue_parser = subcommands.add_parser("issue", help="Run the agent against a GitHub issue")
    issue_parser.add_argument("--repo", help="Repository slug like owner/repo")
    issue_parser.add_argument("--number", type=int, help="Issue number")
    issue_parser.add_argument("--issue-file", type=Path, help="JSON file with title/body/repo/number")

    demo_parser = subcommands.add_parser("demo", help="Run the agent against local issue text")
    demo_parser.add_argument("--repo", help="Repository slug like owner/repo", default="local/workspace")
    demo_parser.add_argument("--issue-title", required=True)
    demo_parser.add_argument("--issue-body", required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = AgentConfig.from_env()
    agent = AutonomousSWEAgent(config)

    if args.command == "issue":
        payload = {}
        if args.issue_file:
            payload = json.loads(args.issue_file.read_text(encoding="utf-8"))
        state = agent.run_issue_to_pr(
            repo=args.repo or payload.get("repo"),
            issue_number=args.number or payload.get("number"),
            issue_title=payload.get("title"),
            issue_body=payload.get("body"),
        )
    else:
        state = agent.run_issue_to_pr(
            repo=args.repo,
            issue_title=args.issue_title,
            issue_body=args.issue_body,
        )

    print(json.dumps(state, indent=2, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
