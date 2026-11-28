import copy

import pytest

from sector_ai_privacy_casebook.cases import load_record


@pytest.fixture(autouse=True)
def _public_only(monkeypatch):
    monkeypatch.setenv("CASEBOOK_NO_CORE", "1")


@pytest.fixture
def good():
    return copy.deepcopy(load_record("northstar_agent_assist_pilot"))
