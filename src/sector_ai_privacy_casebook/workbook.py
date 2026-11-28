"""Run a decision record through review, compare with expectations, and render a case workbook."""

from __future__ import annotations

from typing import Any, Callable

from sector_ai_privacy_casebook.cases import load_case
from sector_ai_privacy_casebook.review import WORKSHEET_30_11, review, status_of


def run(rec: dict[str, Any], scorer: Callable | None = None) -> dict[str, Any]:
    case = load_case(rec["case"])
    gates = review(case, rec)
    r = {"record": rec.get("id", "?"), "title": rec.get("title", ""), "case": case["id"], "chapter": case["chapter"],
         "organization": case["organization"], "sector": case["sector"], "decision": rec.get("memo", {}).get("decision"),
         "choices": rec.get("choices", {}), "gates": gates, "status": status_of(gates)}
    exp = rec.get("expect", {})
    mism = [f"gate {k}: expected {'PASS' if w else 'FAIL'}" for k, w in exp.get("gates", {}).items() if gates[k]["pass"] is not w]
    if "status" in exp and exp["status"] != r["status"]:
        mism.append(f"status: expected {exp['status']}, got {r['status']}")
    r["expectations"] = {"checked": len(exp.get("gates", {})) + ("status" in exp), "mismatches": mism}
    r["assessment"] = {"method": "default (public): PASS when gates and status match the record's expectations",
                       "verdict": "PASS" if not mism else "FAIL"}
    if scorer is not None:
        r["assessment"] = {**scorer(r), "expectations_met": not mism}
        if mism:
            r["assessment"]["verdict"] = "FAIL"
    return r


def workbook(case_id: str) -> str:
    c = load_case(case_id)
    out = [f"# Case workbook: {c['organization']} (Chapter {c['chapter']})", "", f"_Sector: {c['sector']}. Fictional case from the book; not legal advice._",
           "", "## Summary", "", c["summary"], "", "## Facts", ""] + [f"- {x}" for x in c["facts"]]
    out += ["", "## Decision points", ""]
    for dp in c["decision_points"]:
        out += [f"### {dp['id']} ({dp['stage']})", "", dp["prompt"], ""] + [f"- **{k}.** {v}" for k, v in dp["options"].items()] + [""]
    out += ["## Sector review worksheet (30.11)", ""]
    for grp, qs in WORKSHEET_30_11.items():
        out += [f"**{grp}**", ""] + [f"- {q}" for q in qs.values()] + [""]
    out += ["## Stop conditions the record must adopt", ""] + [f"- `{s['id']}`: {s['text']}" for s in c["stop_conditions"]]
    out += ["", f"_{c.get('stop_conditions_source', '')}_", "", "## Changes that need a new review", ""]
    out += [f"- `{r['id']}`: {r['text']}" for r in c["requires_new_review"]] + ["", f"Book: {', '.join(c['book_refs'])}", ""]
    return "\n".join(out)
