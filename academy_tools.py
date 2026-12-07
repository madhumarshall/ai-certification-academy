from __future__ import annotations

import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def copy_text(text: str) -> dict[str, Any]:
    commands: list[list[str]] = []
    if os.name == "nt":
        commands.append(["powershell", "-NoProfile", "-Command", "Set-Clipboard"])
    else:
        for name in ("pbcopy", "wl-copy", "xclip"):
            executable = shutil.which(name)
            if executable:
                commands.append(
                    [executable, "-selection", "clipboard"]
                    if name == "xclip"
                    else [executable]
                )
                break
    for command in commands:
        try:
            result = subprocess.run(
                command,
                input=text,
                text=True,
                capture_output=True,
                timeout=15,
                check=False,
            )
            if result.returncode == 0:
                return {"ok": True, "message": "Copied to clipboard."}
        except (OSError, subprocess.TimeoutExpired):
            continue
    cache = Path.home() / ".cache" / "ai-certification-academy"
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / "copied-content.txt"
    path.write_text(text, encoding="utf-8")
    return {"ok": False, "message": f"Clipboard unavailable; saved to {path}."}


class ProgressStore:
    def __init__(self, root: Path) -> None:
        self.path = root / ".data" / "progress.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"topics": {}, "quiz": {}}
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                raise ValueError("root must be an object")
            return {
                "topics": value.get("topics", {}),
                "quiz": value.get("quiz", {}),
            }
        except (OSError, json.JSONDecodeError, ValueError):
            return {"topics": {}, "quiz": {}}

    def status(self) -> dict[str, Any]:
        return self._load()

    def mark_topic(self, provider: str, topic_id: str) -> dict[str, Any]:
        state = self._load()
        key = f"{provider}:{topic_id}"
        state["topics"][key] = {
            "studiedAt": datetime.now(UTC).isoformat(),
            "provider": provider,
            "topicId": topic_id,
        }
        self._save(state)
        return state

    def record_quiz(
        self, provider: str, topic_id: str, selected: int, correct: bool
    ) -> dict[str, Any]:
        state = self._load()
        key = f"{provider}:{topic_id}"
        item = state["quiz"].setdefault(
            key,
            {"attempts": 0, "correct": 0, "lastSelected": None, "lastAttemptAt": None},
        )
        item["attempts"] += 1
        item["correct"] += int(correct)
        item["lastSelected"] = selected
        item["lastAttemptAt"] = datetime.now(UTC).isoformat()
        self._save(state)
        return state

    def _save(self, state: dict[str, Any]) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        temporary.replace(self.path)
