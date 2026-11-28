"""Load case workbooks and team decision records."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

from sector_ai_privacy_casebook.errors import CaseError

_DATA = resources.files("sector_ai_privacy_casebook") / "data"
CASE_FIELDS = ("id", "chapter", "sector", "organization", "summary", "facts", "decision_points", "stop_conditions", "requires_new_review", "book_refs")


def _dir(name: str) -> dict[str, Any]:
    return {p.name[:-5]: p for p in (_DATA / name).iterdir() if p.name.endswith(".json")}


def load_case(case_id: str) -> dict[str, Any]:
    cases = _dir("cases")
    if case_id not in cases:
        raise CaseError(f"unknown case {case_id!r}")
    c = json.loads(cases[case_id].read_text(encoding="utf-8"))
    missing = [f for f in CASE_FIELDS if f not in c]
    if missing:
        raise CaseError(f"case {case_id} missing {missing}")
    return c


def case_ids() -> list[str]:
    return sorted(_dir("cases"), key=lambda n: load_case(n)["chapter"])


def record_ids() -> list[str]:
    return [n for _, n in sorted((json.loads(p.read_text(encoding="utf-8")).get("order", 99), n) for n, p in _dir("records").items())]


def load_record(name_or_path: str) -> dict[str, Any]:
    recs = _dir("records")
    if name_or_path in recs:
        data = json.loads(recs[name_or_path].read_text(encoding="utf-8"))
    else:
        p = Path(name_or_path)
        if not p.is_file():
            raise CaseError(f"no bundled record or file named {name_or_path!r}")
        data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "case" not in data:
        raise CaseError("decision record must be an object with 'case'")
    if data.get("synthetic") is not True:
        raise CaseError("decision record must be marked \"synthetic\": true")
    load_case(data["case"])
    return data
