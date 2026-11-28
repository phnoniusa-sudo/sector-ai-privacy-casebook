"""``casebook demo | run | cases | workbook | records | gates | worksheet | patterns``."""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path
from typing import Any

from sector_ai_privacy_casebook import DISCLAIMER, __version__
from sector_ai_privacy_casebook.cases import case_ids, load_case, load_record, record_ids
from sector_ai_privacy_casebook.errors import CaseError
from sector_ai_privacy_casebook.plugins import core_status, load_core
from sector_ai_privacy_casebook.review import GATES, WORKSHEET_30_11
from sector_ai_privacy_casebook.workbook import run, workbook

MARK = {True: "PASS", False: "FAIL"}
PATTERNS = ["sector_blindness", "vendor_delegation", "label_reliance", "accuracy_only", "generic_explanation", "no_remedy",
            "stale_legal_map", "one_time_approval", "no_fallback"]


def _scorer(spec: str | None):
    if spec is None:
        core = load_core()
        return getattr(core, "score", None) if core else None
    if spec == "none":
        return None
    if ":" not in spec:
        raise CaseError("--scorer must look like 'module:function' or 'none'")
    mod, fn = spec.split(":", 1)
    try:
        return getattr(importlib.import_module(mod), fn)
    except (ImportError, AttributeError) as exc:
        raise CaseError(f"cannot load scorer {spec!r}: {exc}") from exc


def render(r: dict[str, Any]) -> str:
    lines = [f"== {r['record']}: {r['title']}", f"   case: {r['case']} (ch. {r['chapter']}) | {r['organization']}",
             f"   sector: {r['sector']} | memo decision: {r['decision']}", "", "Review gates:"]
    for g, res in r["gates"].items():
        lines.append(f"  [{MARK[res['pass']]}] {g:<20} {GATES[g][0]:<30} {GATES[g][1]}")
        lines += [f"         - {f}" for f in res["findings"][:3]]
    exp = r["expectations"]
    lines += ["", f"Record status: {r['status']}", f"Expectations: {exp['checked'] - len(exp['mismatches'])}/{exp['checked']} met"]
    lines += [f"  MISMATCH {m}" for m in exp["mismatches"]]
    a = r["assessment"]
    lines.append(f"Assessment: {a['verdict']}  ({a['method']})")
    if "choices_correct" in a:
        lines.append(f"Core decision-point key: {a['choices_correct']} choices match the book's direction; {a.get('band', '')}")
        lines += [f"  - {m}" for m in a.get("choice_feedback", [])[:4]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="casebook", description="Sector AI privacy casebook (book Ch. 30, 41-44, 47). Not legal advice.")
    ap.add_argument("--version", action="version", version=f"casebook {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    demo = sub.add_parser("demo")
    rp = sub.add_parser("run", help="review a bundled or your own synthetic decision record")
    rp.add_argument("record")
    for p in (demo, rp):
        p.add_argument("--json", action="store_true")
        p.add_argument("--out", type=Path)
        p.add_argument("--scorer")
    wb = sub.add_parser("workbook", help="print a case workbook (Markdown)")
    wb.add_argument("case")
    wb.add_argument("--out", type=Path)
    for name in ("cases", "records", "gates", "worksheet", "patterns"):
        sub.add_parser(name)
    a = ap.parse_args(argv)
    if a.cmd == "cases":
        for c in case_ids():
            case = load_case(c)
            print(f"{c:<26} ch. {case['chapter']:<3} {case['organization']}")
        return 0
    if a.cmd == "records":
        print("\n".join(record_ids()))
        return 0
    if a.cmd == "gates":
        for g, (ref, text) in GATES.items():
            print(f"{g:<20} {ref:<30} {text}")
        return 0
    if a.cmd == "worksheet":
        print("Sector review worksheet (30.11)")
        for grp, qs in WORKSHEET_30_11.items():
            print(f"\n{grp}")
            print("\n".join(f"  [{k}] {q}" for k, q in qs.items()))
        return 0
    if a.cmd == "patterns":
        print("Common failure patterns (30.13), each checked as a gate:")
        print("\n".join(f"  {p:<20} {GATES[p][1]}" for p in PATTERNS))
        return 0
    try:
        if a.cmd == "workbook":
            text = workbook(a.case)
            if a.out:
                a.out.write_text(text, encoding="utf-8")
            print(text)
            return 0
        scorer = _scorer(a.scorer)
        names = record_ids() if a.cmd == "demo" else [a.record]
        reports = [run(load_record(n), scorer=scorer) for n in names]
    except (CaseError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    payload: Any = {**reports[0], "disclaimer": DISCLAIMER} if a.cmd == "run" else {"reports": reports, "disclaimer": DISCLAIMER}
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"casebook {__version__} | private core: {core_status() if a.scorer is None else 'not used'} | {len(case_ids())} cases")
        print(f"NOTE: {DISCLAIMER}\n")
        print("\n\n".join(render(r) for r in reports))
        ok = sum(r["assessment"]["verdict"] == "PASS" for r in reports)
        print(f"\nSummary: {ok}/{len(reports)} decision records reviewed as expected. Fictional cases. Not legal advice.")
    return 0 if all(r["assessment"]["verdict"] == "PASS" for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
