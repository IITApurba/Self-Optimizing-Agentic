from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


@dataclass
class MemoryEntry:
    run_id: str
    stage: str
    timestamp: str
    payload: dict[str, Any]


class ExecutionMemory:
    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.memory_file = self.base_dir / "execution_memory.jsonl"

    def append(self, run_id: str, stage: str, payload: dict[str, Any]) -> MemoryEntry:
        entry = MemoryEntry(
            run_id=run_id,
            stage=stage,
            timestamp=datetime.now(timezone.utc).isoformat(),
            payload=payload,
        )
        with self.memory_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(entry), ensure_ascii=True) + "\n")
        return entry

    def recent(self, limit: int = 10) -> list[MemoryEntry]:
        if not self.memory_file.exists():
            return []
        lines = self.memory_file.read_text(encoding="utf-8").splitlines()[-limit:]
        entries: list[MemoryEntry] = []
        for line in lines:
            if not line.strip():
                continue
            raw = json.loads(line)
            entries.append(MemoryEntry(**raw))
        return entries
