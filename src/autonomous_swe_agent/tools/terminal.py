from __future__ import annotations

from dataclasses import dataclass
import subprocess
from pathlib import Path
from typing import Mapping


@dataclass
class TerminalResult:
    command: str
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool


@dataclass
class TerminalTool:
    workspace_root: Path

    def __post_init__(self) -> None:
        self.workspace_root = self.workspace_root.resolve()

    def run(
        self,
        command: str,
        *,
        timeout_seconds: int = 120,
        env: Mapping[str, str] | None = None,
    ) -> TerminalResult:
        try:
            completed = subprocess.run(
                command,
                cwd=self.workspace_root,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=dict(env) if env is not None else None,
            )
            return TerminalResult(
                command=command,
                returncode=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                timed_out=False,
            )
        except subprocess.TimeoutExpired as error:
            return TerminalResult(
                command=command,
                returncode=124,
                stdout=error.stdout or "",
                stderr=error.stderr or f"Command timed out after {timeout_seconds} seconds",
                timed_out=True,
            )
