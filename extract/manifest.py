"""JSON manifest that records every extracted file and every run (lineage + execution times for the report)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Manifest:
    """Every update re-reads the file first, so two extraction commands can run at the same time."""

    def __init__(self, path: Path):
        self.path = path

    def _load(self) -> dict[str, Any]:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return {"files": {}, "runs": []}

    def get_file(self, key: str) -> dict | None:
        return self._load()["files"].get(key)

    def record_file(self, key: str, info: dict) -> None:
        data = self._load()
        data["files"][key] = info
        self._save(data)

    def record_run(self, info: dict) -> None:
        data = self._load()
        data["runs"].append(info)
        self._save(data)

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.stem}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
