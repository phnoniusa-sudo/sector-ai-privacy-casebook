# Design outline

## Purpose

Discussion workbooks and a decision-record reviewer for the book's sector case studies and capstone (Ch. 30, 41-44, 47).

## Pipeline

1. `cases.py` loads the five case workbooks (`data/cases`) and team decision records (`data/records`, or your own JSON).
2. `review.py` applies 13 gates: the 30.11 worksheet, the nine 30.13 failure patterns, stop conditions, scope boundary and decision memo. Blocking gates make a record BLOCKED; others make it GAPS.
3. `workbook.py` runs a record, compares it with `expect`, and renders a case workbook in Markdown.
4. `plugins.py` loads the private core when installed (`CASEBOOK_NO_CORE=1` disables it); the core scores the record's decision-point choices against answer keys.

## Disclaimer

Educational material only. Not legal advice. Not affiliated with IAPP. Consult current primary authority and qualified counsel before use in a real organization.
