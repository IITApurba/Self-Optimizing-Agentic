from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import sqlite3
from pathlib import Path
from typing import Any


@dataclass
class CheckpointRecord:
    run_id: str
    stage: str
    timestamp: str
    state: dict[str, Any]


class SQLiteCheckpointStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    state_json TEXT NOT NULL
                )
                """
            )
            connection.execute("CREATE INDEX IF NOT EXISTS idx_checkpoints_run_id ON checkpoints(run_id)")
            connection.commit()

    def save(self, run_id: str, stage: str, state: dict[str, Any]) -> CheckpointRecord:
        record = CheckpointRecord(
            run_id=run_id,
            stage=stage,
            timestamp=datetime.now(timezone.utc).isoformat(),
            state=state,
        )
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO checkpoints (run_id, stage, timestamp, state_json) VALUES (?, ?, ?, ?)",
                (record.run_id, record.stage, record.timestamp, json.dumps(record.state, ensure_ascii=True)),
            )
            connection.commit()
        return record

    def latest(self, run_id: str) -> CheckpointRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT run_id, stage, timestamp, state_json FROM checkpoints WHERE run_id = ? ORDER BY id DESC LIMIT 1",
                (run_id,),
            ).fetchone()
        if row is None:
            return None
        return CheckpointRecord(run_id=row[0], stage=row[1], timestamp=row[2], state=json.loads(row[3]))

    def history(self, run_id: str) -> list[CheckpointRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT run_id, stage, timestamp, state_json FROM checkpoints WHERE run_id = ? ORDER BY id ASC",
                (run_id,),
            ).fetchall()
        return [CheckpointRecord(run_id=row[0], stage=row[1], timestamp=row[2], state=json.loads(row[3])) for row in rows]
