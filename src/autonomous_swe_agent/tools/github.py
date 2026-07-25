from __future__ import annotations

from dataclasses import dataclass
import json
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


@dataclass
class GitHubClient:
    token: str | None
    repository: str
    api_base: str = "https://api.github.com"

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = f"{self.api_base}{path}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "autonomous-software-engineering-agent",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API request failed: {error.code} {body}") from error

    def get_issue(self, number: int) -> dict:
        owner, repo = self.repository.split("/", 1)
        return self._request("GET", f"/repos/{quote(owner)}/{quote(repo)}/issues/{number}")

    def create_pull_request(self, *, title: str, body: str, head: str, base: str) -> dict:
        owner, repo = self.repository.split("/", 1)
        return self._request(
            "POST",
            f"/repos/{quote(owner)}/{quote(repo)}/pulls",
            payload={"title": title, "body": body, "head": head, "base": base, "draft": True},
        )

    def add_comment(self, *, issue_number: int, body: str) -> dict:
        owner, repo = self.repository.split("/", 1)
        return self._request(
            "POST",
            f"/repos/{quote(owner)}/{quote(repo)}/issues/{issue_number}/comments",
            payload={"body": body},
        )
