import json
import runpy
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from snf_quality_intelligence.eval_scorecard import RUNNER, scorecard

PAGE = Path(__file__).resolve().parents[2] / "pages/6_Briefing_Evaluation.py"
ENV = "SNF_BRIEFING_SCORECARD"


def test_unconfigured(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    app = AppTest.from_file(str(PAGE)).run()
    assert not app.exception and app.info and not app.metric


@pytest.mark.parametrize("variant", ["missing", "invalid", "duplicate", "stale", "live", "valid"])
def test_local_card(variant, tmp_path, monkeypatch):
    path = tmp_path / "card.json"
    monkeypatch.setenv(ENV, str(path))
    card = runpy.run_path(str(RUNNER))["run"]()
    if variant == "stale":
        card = scorecard(card["rows"], {**card["sources"], "runner": "0" * 64})
    if variant == "live":
        card["mode"] = "live"
    text = json.dumps(card)
    if variant == "duplicate":
        text = '{"mode":"synthetic-local",' + text[1:]
    if variant != "missing":
        path.write_text("{" if variant == "invalid" else text, encoding="utf-8")
    app = AppTest.from_file(str(PAGE)).run()
    assert not app.exception and not app.button and not app.text_input
    if variant == "valid":
        assert not app.error and app.metric[0].value == "2/2"
        assert app.table and "Synthetic" in app.caption[0].value
    else:
        assert app.error and not app.metric and not app.table
