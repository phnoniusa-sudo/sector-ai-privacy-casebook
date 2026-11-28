# sector-ai-privacy-casebook

[![ci](https://github.com/phnoniusa-sudo/sector-ai-privacy-casebook/actions/workflows/ci.yml/badge.svg)](https://github.com/phnoniusa-sudo/sector-ai-privacy-casebook/actions/workflows/ci.yml)

**Five case studies, one review method.** Discussion workbooks for the book's sector case studies and capstone, plus a reviewer that checks a team's *decision record* for each case. The reviewer applies the 30.11 sector review worksheet, turns each of the nine 30.13 failure patterns into a gate, checks that the record adopts every stop condition the case lists, keeps features that need a new review switched off, and checks the decision memo for a decision, residual risks, owners, reassessment triggers and pause authority, with no zero-risk claims.

Companion code for **"AI Governance, Privacy, and U.S. Data Protection: A Practitioner's Guide to Responsible AI, Privacy Operations, and CIPP/US Readiness"** by G. Phnoni (Chapters 30, 41-44 and 47).

> **Not legal advice.** This is an independent educational project, not affiliated with or endorsed by IAPP or any government agency. The organizations are the book's fictional case-study companies. Sector obligations depend on the entity, activity, data, jurisdiction and facts. Confirm current primary authority with qualified counsel before relying on anything here (book 30, source notes).

| Case (chapter) | Sector (30.x) | What the workbook covers |
|---|---|---|
| Northstar Home & Outdoor (41) | Customer service GenAI | Internal agent-assist boundary, permission-enforced limits, staged launch, stop conditions, decision memo |
| Meridian Components (42) | Hiring and employee analytics (30.5) | CandidateRank vs WorkPulse, "decision support" labels, job-related validation, accommodation, the worked deploy decision |
| HarborWell (43) | Health app (30.4) | "Health app" is not a legal status; SDK gate; the 11-day ad-SDK disclosure incident |
| Harbor State Bank (44) | Consumer credit (30.3) | Vendor claims vs evidence, adverse-action reason accuracy, automation scope, vendor logging incident |
| Northstar Guide (47) | Benefits, health-related data | Capstone launch: release gates, AI incident triggers, change control, rollback, executive memo |

Each workbook has the case facts, four decision points with options, the 30.11 worksheet, the stop conditions and the changes that need a new review.

> Decision-point answer keys with the book's rationale, facilitator guides, extra answer-keyed decision records and a choice-scoring rubric live in a private companion repository, available on request. This public repo runs completely without them.

## Quickstart

```bash
git clone https://github.com/phnoniusa-sudo/sector-ai-privacy-casebook
cd sector-ai-privacy-casebook
python -m pip install -e ".[dev]"            # stdlib-only at runtime; pytest for tests
casebook demo                                 # review five decision records
casebook workbook meridian_hiring --out workbook.md
casebook run harborwell_relaunch --json --out report.json
casebook cases | casebook worksheet | casebook patterns | casebook gates
python -m pytest
```

Requires Python 3.10+. No network, no third-party runtime dependencies, deterministic output.

## Bundled decision records (fictional)

| Record | What it shows | Status |
|---|---|---|
| `northstar_agent_assist_pilot` | Internal drafting pilot with every control in place; conditional approval | READY_FOR_DECISION |
| `meridian_first_stage_filter` | Automatic rejection on, WorkPulse switched on without review, recruiters routinely rely on the score, accuracy-only evaluation, no timely human decision | BLOCKED |
| `harborwell_relaunch` | SDK gate in place, but the legal map is over a year old and one stop condition is missing | GAPS |
| `harbor_bank_conditional_pilot` | Officer review of every recommendation, evidence conditions on the vendor | READY_FOR_DECISION |
| `northstar_guide_rushed_launch` | Six-week full launch with member chat on, vendor claims accepted, one change trigger, and a memo that says controls "eliminate risk and guarantee compliance" | BLOCKED |

BLOCKED means a blocking gate failed (vendor delegation, label reliance, no remedy, scope boundary or decision memo). GAPS means another gate failed.

## Demo output (second record)

```
== meridian_first_stage_filter: Meridian: CandidateRank as an automatic first-stage filter, WorkPulse switched on
   case: meridian_hiring (ch. 42) | Meridian Components (fictional manufacturer, 8,000 employees, several states)
   sector: Hiring, employment and workplace analytics (30.5) | memo decision: approve_with_conditions

Review gates:
  [PASS] sector_worksheet     30.11                          Every sector review worksheet question has a specific answer
  [PASS] sector_blindness     30.13                          The legal map is sector-specific, not just a general AI policy
  [PASS] vendor_delegation    30.13, 44                      Accountability stays with the organization; vendor claims are not accepted without evidence
  [FAIL] label_reliance       30.13, 42.1, 30.12             'Advisory' or 'human in the loop' is backed by time, information, authority and no routine reliance
         - human review lacks time
         - 'decision support' label but reviewers routinely rely on the output
  [FAIL] accuracy_only        30.13, 30.2                    Evaluation covers more than aggregate accuracy (subgroups, accessibility, privacy, recourse, outcomes)
         - evaluation omits: accessibility, privacy, recourse, subgroup
  [PASS] generic_explanation  30.13, 30.2                    Notices identify the actual information or reasons that influenced the result
  [FAIL] no_remedy            30.13                          Affected people can correct data, request review and obtain a timely human decision
         - no timely human decision
  [PASS] stale_legal_map      30.13                          The legal map was verified within the review window
  [PASS] one_time_approval    30.13, 41.9, 47 §11.2          Material model, data, population or workflow changes trigger reassessment
  [PASS] no_fallback          30.13, 47 §11.3                A tested safe alternative exists if the system is suspended
  [PASS] stop_conditions      41.11, 42.15, 43, 44, 47 §10.1 The record adopts every stop condition the case lists
  [FAIL] scope_boundary       41.1, 42.16, 44 §2, 47 §1      Features that need a new review are not enabled without it
         - enabled without new review: automatic rejection below a score threshold
         - enabled without new review: WorkPulse employee rankings
  [PASS] decision_memo        41.13, 42.16, 47 §12           The memo states a decision, residual risks, owners, reassessment triggers and pause authority, without zero-risk claims

Record status: BLOCKED
Expectations: 14/14 met
Assessment: PASS  (default (public): PASS when gates and status match the record's expectations)
```

## Limits

- The reviewer checks the structure and completeness of a decision record, not whether the judgments in it are right.
- The legal-map review window (180 days by default) is illustrative; the book sets no number.
- Stop conditions for HarborWell and Harbor State Bank are drawn from those chapters' policies and incidents. The other three cases list them explicitly.

## License

MIT. See [LICENSE](LICENSE).
