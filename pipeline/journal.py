"""An append-only log, one JSON object per line. Anything that looks like a credential is hidden."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

SECRET_WORDS = ("key", "token", "secret", "password", "signature", "authorization")


def hide_secrets(value):
    if isinstance(value, dict):
        return {k: "[hidden]" if any(w in str(k).lower() for w in SECRET_WORDS) else hide_secrets(v)
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [hide_secrets(v) for v in value]
    return value


class Journal:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: str, **details) -> None:
        row = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event, **hide_secrets(details)}
        with self.path.open("a") as f:
            f.write(json.dumps(row, default=str) + "\n")

    def read(self) -> list[dict]:
        return [json.loads(line) for line in self.path.read_text().splitlines()] if self.path.exists() else []
