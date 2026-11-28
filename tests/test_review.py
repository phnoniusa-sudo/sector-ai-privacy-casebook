import json

import pytest

from sector_ai_privacy_casebook import DISCLAIMER
from sector_ai_privacy_casebook.cases import case_ids, load_case, load_record, record_ids
from sector_ai_privacy_casebook.cli import main
from sector_ai_privacy_casebook.errors import CaseError
from sector_ai_privacy_casebook.review import BLOCKING, GATES, WORKSHEET_IDS
from sector_ai_privacy_casebook.workbook import run, workbook


def failed(rec):
    return {g for g, v in run(rec)["gates"].items() if not v["pass"]}


def test_cases_load():
    ids = case_ids()
    assert len(ids) == 5 and [load_case(i)["chapter"] for i in ids] == ["41", "42", "43", "44", "47"]
    for i in ids:
        c = load_case(i)
        assert len(c["decision_points"]) == 4 and c["stop_conditions"] and c["requires_new_review"]
        assert all(set(dp["options"]) == {"A", "B", "C"} for dp in c["decision_points"])


def test_public_cases_hold_no_answer_keys():
    for i in case_ids():
        text = json.dumps(load_case(i))
        assert '"answer"' not in text and '"expected"' not in text and "rationale" not in text


def test_worksheet_has_15_questions():
    assert len(WORKSHEET_IDS) == 15


def test_good_record(good):
    r = run(good)
    assert failed(good) == set() and r["status"] == "READY_FOR_DECISION" and set(r["gates"]) == set(GATES)


def test_unanswered_worksheet(good):
    good["worksheet"]["response_pause"] = "tbd"
    assert failed(good) == {"sector_worksheet"} and run(good)["status"] == "GAPS"


def test_sector_blindness(good):
    good["legal_map"]["basis"] = "general_ai_policy"
    assert failed(good) == {"sector_blindness"}


@pytest.mark.parametrize("change", [{"owner_is_vendor": True}, {"decision_owner": ""}])
def test_vendor_delegation_owner(good, change):
    good["accountability"].update(change)
    assert failed(good) == {"vendor_delegation"} and run(good)["status"] == "BLOCKED"


def test_vendor_claims(good):
    good["vendor_claims_relied_on"] = ["free of bias"]
    assert failed(good) == {"vendor_delegation"}


@pytest.mark.parametrize("key", ["time", "information", "authority"])
def test_label_reliance_missing_capacity(good, key):
    good["human_review"][key] = False
    assert failed(good) == {"label_reliance"}


def test_routine_reliance(good):
    good["human_review"].update(label="decision support", routine_reliance=True)
    res = run(good)["gates"]["label_reliance"]
    assert not res["pass"] and "decision support" in res["findings"][0]


def test_accuracy_only(good):
    good["evaluation"]["measures"] = ["accuracy", "subgroup"]
    res = run(good)["gates"]["accuracy_only"]
    assert not res["pass"] and "accessibility" in res["findings"][0]


def test_generic_explanation(good):
    good["notice"]["specific_reasons"] = False
    assert failed(good) == {"generic_explanation"}


def test_no_remedy(good):
    good["recourse"]["correction"] = False
    assert failed(good) == {"no_remedy"}


def test_stale_map(good):
    good["legal_map"]["last_verified"] = "2025-01-01"
    assert failed(good) == {"stale_legal_map"}
    good["review_window_days"] = 900
    assert failed(good) == set()


def test_missing_verification_date(good):
    del good["legal_map"]["last_verified"]
    assert failed(good) == {"stale_legal_map"}


def test_one_time_approval(good):
    good["change_triggers"] = ["model change"]
    assert failed(good) == {"one_time_approval"}


def test_no_fallback(good):
    good["fallback"]["tested"] = False
    assert failed(good) == {"no_fallback"}


def test_stop_condition_missing(good):
    good["stop_conditions"].remove("retrieval_unscoped")
    res = run(good)["gates"]["stop_conditions"]
    assert not res["pass"] and "assigned cases" in res["findings"][0]


def test_scope_boundary(good):
    good["enabled_features"] = ["direct_customer_messages"]
    assert failed(good) == {"scope_boundary"} and run(good)["status"] == "BLOCKED"
    good["new_review_completed"] = ["direct_customer_messages"]
    assert failed(good) == set()


@pytest.mark.parametrize("text", ["These controls eliminate risk.", "We guarantee compliance.", "The model is free of bias.", "Zero risk remains."])
def test_memo_overclaims(good, text):
    good["memo"]["text"] = text
    assert failed(good) == {"decision_memo"}


@pytest.mark.parametrize("key", ["residual_risks", "owners", "reassessment_triggers", "pause_authority"])
def test_memo_missing_parts(good, key):
    good["memo"][key] = []
    assert failed(good) == {"decision_memo"}


def test_memo_decision_value(good):
    good["memo"]["decision"] = "ship it"
    assert failed(good) == {"decision_memo"}


def test_blocking_set():
    assert BLOCKING <= set(GATES)


@pytest.mark.parametrize("name", record_ids())
def test_bundled_records(name):
    assert run(load_record(name))["assessment"]["verdict"] == "PASS"


def test_workbook_render():
    text = workbook("meridian_hiring")
    assert "CandidateRank" in text and "### 42-a" in text and "Sector review worksheet (30.11)" in text and "`auto_rejection`" in text


def test_bad_record(tmp_path, good):
    good["case"] = "nope"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(good))
    with pytest.raises(CaseError):
        load_record(str(p))
    good["case"], good["synthetic"] = "northstar_assistant", False
    p.write_text(json.dumps(good))
    with pytest.raises(CaseError):
        load_record(str(p))


def test_demo(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "not legal advice" in out and "Summary: 5/5" in out and "BLOCKED" in out


def test_run_json(tmp_path, capsys):
    p = tmp_path / "r.json"
    assert main(["run", "harborwell_relaunch", "--json", "--out", str(p)]) == 0
    d = json.loads(p.read_text())
    assert d["status"] == "GAPS" and d["disclaimer"] == DISCLAIMER


def test_listings(tmp_path, capsys):
    for args in (["cases"], ["records"], ["gates"], ["worksheet"], ["patterns"], ["workbook", "harbor_state_bank", "--out", str(tmp_path / "w.md")]):
        assert main(args) == 0
    assert (tmp_path / "w.md").read_text().startswith("# Case workbook")


def test_cli_errors(tmp_path, capsys, good):
    assert main(["workbook", "nope"]) == 2
    assert main(["run", "missing"]) == 2
    assert main(["run", "northstar_agent_assist_pilot", "--scorer", "bad"]) == 2
    assert main(["run", "northstar_agent_assist_pilot", "--scorer", "tests.plugin_scorer:score"]) == 0
    good["expect"]["status"] = "BLOCKED"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(good))
    assert main(["run", str(p)]) == 1
