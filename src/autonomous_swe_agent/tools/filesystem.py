from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileSystemTool:
    root: Path

    def __post_init__(self) -> None:
        self.root = self.root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, relative_path: str | Path) -> Path:
        candidate = (self.root / Path(relative_path)).resolve()
        if self.root not in candidate.parents and candidate != self.root:
            raise ValueError(f"Path escapes workspace root: {relative_path}")
        return candidate

    def read_text(self, relative_path: str | Path) -> str:
        return self._resolve(relative_path).read_text(encoding="utf-8")

    def write_text(self, relative_path: str | Path, content: str) -> Path:
        path = self._resolve(relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def list_paths(self, relative_path: str | Path = ".") -> list[str]:
        path = self._resolve(relative_path)
        if not path.exists():
            return []
        return sorted(item.relative_to(self.root).as_posix() for item in path.rglob("*") if item.is_file())

    def tree(self, depth: int = 2) -> str:
        entries: list[str] = []
        for item in sorted(self.root.rglob("*")):
            if item.is_dir():
                continue
            rel = item.relative_to(self.root)
            if len(rel.parts) <= depth:
                entries.append(rel.as_posix())
        return "\n".join(entries)
