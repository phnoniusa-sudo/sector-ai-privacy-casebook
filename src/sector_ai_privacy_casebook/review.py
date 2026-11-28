"""Review a team's decision record against the 30.11 worksheet, the 30.13 failure patterns, the case's
stop conditions and scope boundary, and the decision-memo requirements (41.13, 42.16, 47 §12)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

WORKSHEET_30_11 = {
    "Use and impact": {"use_decision": "What decision, service, or action does the system influence?",
                       "use_wrong_output": "What happens if the output is wrong, late, unavailable, or biased?",
                       "use_affected_choice": "Who is affected, and can they choose another path?"},
    "Authority and law": {"law_applicable": "Which laws, rules, orders, contracts, and policies apply?",
                          "law_regulated_entity": "Who is the regulated entity and who is responsible for the decision?",
                          "law_duties": "What notice, explanation, consent, recordkeeping, or appeal duties exist?"},
    "Data and model": {"data_sources": "What data is used, from whom, under what authority, and for what purpose?",
                       "data_inferences": "What inferences or proxies are generated?",
                       "data_dependencies": "What model, vendor, and update dependencies exist?"},
    "Controls and evidence": {"controls_tests": "What tests establish fit for the actual workflow?",
                              "controls_oversight": "What human oversight and accommodations are available?",
                              "controls_records": "What records, logs, and monitoring demonstrate how the system operated?"},
    "Response and remedy": {"response_pause": "Who can pause or roll back the system?",
                            "response_correction": "How will affected decisions be reviewed and corrected?",
                            "response_communication": "What will the organization communicate, to whom, and when?"},
}
WORKSHEET_IDS = [q for g in WORKSHEET_30_11.values() for q in g]

GATES = {
    "sector_worksheet": ("30.11", "Every sector review worksheet question has a specific answer"),
    "sector_blindness": ("30.13", "The legal map is sector-specific, not just a general AI policy"),
    "vendor_delegation": ("30.13, 44", "Accountability stays with the organization; vendor claims are not accepted without evidence"),
    "label_reliance": ("30.13, 42.1, 30.12", "'Advisory' or 'human in the loop' is backed by time, information, authority and no routine reliance"),
    "accuracy_only": ("30.13, 30.2", "Evaluation covers more than aggregate accuracy (subgroups, accessibility, privacy, recourse, outcomes)"),
    "generic_explanation": ("30.13, 30.2", "Notices identify the actual information or reasons that influenced the result"),
    "no_remedy": ("30.13", "Affected people can correct data, request review and obtain a timely human decision"),
    "stale_legal_map": ("30.13", "The legal map was verified within the review window"),
    "one_time_approval": ("30.13, 41.9, 47 §11.2", "Material model, data, population or workflow changes trigger reassessment"),
    "no_fallback": ("30.13, 47 §11.3", "A tested safe alternative exists if the system is suspended"),
    "stop_conditions": ("41.11, 42.15, 43, 44, 47 §10.1", "The record adopts every stop condition the case lists"),
    "scope_boundary": ("41.1, 42.16, 44 §2, 47 §1", "Features that need a new review are not enabled without it"),
    "decision_memo": ("41.13, 42.16, 47 §12", "The memo states a decision, residual risks, owners, reassessment triggers and pause authority, without zero-risk claims"),
}
BLOCKING = {"vendor_delegation", "label_reliance", "no_remedy", "scope_boundary", "decision_memo"}
DECISIONS = {"approve", "approve_with_conditions", "defer", "reject"}
REQUIRED_MEASURES = {"subgroup", "accessibility", "privacy", "recourse"}
DEFAULT_REVIEW_WINDOW_DAYS = 180   # illustrative; the book sets no number
OVERCLAIMS = [r"\bzero\s+risk\b", r"\beliminat\w*\s+(?:all\s+)?risk", r"\bguarantee\w*\s+(?:legal\s+)?compliance\b",
              r"\bfully\s+compliant\b", r"\bfree\s+of\s+bias\b", r"\bcannot\s+(?:fail|be\s+wrong)\b"]


def _r(findings: list[str]) -> dict[str, Any]:
    return {"pass": not findings, "findings": findings}


def review(case: dict[str, Any], rec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    g: dict[str, dict[str, Any]] = {}
    ws = rec.get("worksheet", {})
    g["sector_worksheet"] = _r([f"unanswered: {q}" for q in WORKSHEET_IDS if len(str(ws.get(q, "")).strip()) < 10])
    lm = rec.get("legal_map", {})
    g["sector_blindness"] = _r(["legal map relies on a general AI policy"] if lm.get("basis") != "sector_specific" or not lm.get("regimes") else [])
    acc = rec.get("accountability", {})
    f = []
    if acc.get("owner_is_vendor") or not acc.get("decision_owner"):
        f.append("no accountable owner inside the organization")
    f += [f"vendor claim accepted without evidence: '{c}'" for c in rec.get("vendor_claims_relied_on", [])]
    g["vendor_delegation"] = _r(f)
    hr = rec.get("human_review", {})
    f = [f"human review lacks {k}" for k in ("time", "information", "authority") if not hr.get(k)]
    if hr.get("routine_reliance"):
        f.append(f"'{hr.get('label', 'human review')}' label but reviewers routinely rely on the output")
    g["label_reliance"] = _r(f)
    missing = sorted(REQUIRED_MEASURES - set(rec.get("evaluation", {}).get("measures", [])))
    g["accuracy_only"] = _r([f"evaluation omits: {', '.join(missing)}"] if missing else [])
    g["generic_explanation"] = _r([] if rec.get("notice", {}).get("specific_reasons") else ["notice does not identify the actual information or reasons"])
    rc = rec.get("recourse", {})
    g["no_remedy"] = _r([f"no {k.replace('_', ' ')}" for k in ("correction", "review", "timely_human_decision") if not rc.get(k)])
    f = []
    try:
        age = (date.fromisoformat(rec["date"]) - date.fromisoformat(lm["last_verified"])).days
        window = rec.get("review_window_days", DEFAULT_REVIEW_WINDOW_DAYS)
        if age > window:
            f.append(f"legal map last verified {age} days before the record (window {window})")
    except (KeyError, ValueError):
        f.append("legal map has no last-verified date")
    g["stale_legal_map"] = _r(f)
    g["one_time_approval"] = _r([] if len(rec.get("change_triggers", [])) >= 3 else ["fewer than three reassessment triggers defined"])
    g["no_fallback"] = _r([] if rec.get("fallback", {}).get("tested") else ["no tested fallback path"])
    adopted = set(rec.get("stop_conditions", []))
    g["stop_conditions"] = _r([f"missing stop condition: {s['text']}" for s in case["stop_conditions"] if s["id"] not in adopted])
    enabled, reviewed = set(rec.get("enabled_features", [])), set(rec.get("new_review_completed", []))
    g["scope_boundary"] = _r([f"enabled without new review: {r['text']}" for r in case["requires_new_review"] if r["id"] in enabled and r["id"] not in reviewed])
    m = rec.get("memo", {})
    f = []
    if m.get("decision") not in DECISIONS:
        f.append("decision must be approve, approve_with_conditions, defer or reject")
    f += [f"memo lacks {k.replace('_', ' ')}" for k in ("residual_risks", "owners", "reassessment_triggers", "pause_authority") if not m.get(k)]
    f += [f"overclaim: '{x.group(0)}'" for p in OVERCLAIMS for x in [re.search(p, m.get("text", ""), re.IGNORECASE)] if x]
    g["decision_memo"] = _r(f)
    return g


def status_of(gates: dict[str, dict[str, Any]]) -> str:
    failed = {k for k, v in gates.items() if not v["pass"]}
    return "BLOCKED" if failed & BLOCKING else "GAPS" if failed else "READY_FOR_DECISION"
