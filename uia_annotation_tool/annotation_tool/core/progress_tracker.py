"""어노테이션 진행 상황을 JSON 파일로 관리."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

_BASE = Path(__file__).parent.parent  # annotation_tool/
PROGRESS_FILE = _BASE / "annotation_progress.json"


def _load() -> dict:
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"cases": {}, "last_case": None}


def _save(data: dict) -> None:
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_status(case_id: str) -> str:
    """'done' | 'saved' | 'pending'"""
    data = _load()
    return data["cases"].get(case_id, {}).get("status", "pending")


def mark_saved(case_id: str) -> None:
    data = _load()
    entry = data["cases"].setdefault(case_id, {})
    if entry.get("status") != "done":
        entry["status"] = "saved"
    entry["saved_at"] = datetime.now().isoformat(timespec="seconds")
    data["last_case"] = case_id
    _save(data)


def mark_done(case_id: str) -> None:
    data = _load()
    entry = data["cases"].setdefault(case_id, {})
    entry["status"] = "done"
    entry["done_at"] = datetime.now().isoformat(timespec="seconds")
    data["last_case"] = case_id
    _save(data)


def mark_pending(case_id: str) -> None:
    data = _load()
    if case_id in data["cases"]:
        data["cases"][case_id]["status"] = "pending"
    _save(data)


def get_last_case() -> str | None:
    return _load().get("last_case")


def get_all_statuses(cases: list[str]) -> dict[str, str]:
    data = _load()
    return {c: data["cases"].get(c, {}).get("status", "pending") for c in cases}


def stats(cases: list[str]) -> dict:
    statuses = get_all_statuses(cases)
    done    = sum(1 for s in statuses.values() if s == "done")
    saved   = sum(1 for s in statuses.values() if s == "saved")
    pending = sum(1 for s in statuses.values() if s == "pending")
    return {"total": len(cases), "done": done, "saved": saved, "pending": pending}
