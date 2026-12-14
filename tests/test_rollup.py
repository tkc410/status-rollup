"""Tests for the deterministic rollup over the bundled sample engagements (asof pinned to 2026-12-14)."""
from pathlib import Path

import pytest

from statusrollup import rollup

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples" / "engagements"


@pytest.fixture(scope="module")
def data():
    return rollup(SAMPLES)


def _by_id(data, eid):
    return next(e for e in data["engagements"] if e["id"] == eid)


def test_asof_pinned(data):
    assert data["asof"] == "2026-12-14"


def test_rag_counts(data):
    assert data["portfolio"]["rag"] == {"green": 1, "yellow": 1, "red": 1}
    assert data["portfolio"]["total"] == 3


def test_overall_health_is_red_when_any_red(data):
    assert data["portfolio"]["health"] == "red"


def test_globex_overdue_milestone_detected(data):
    globex = _by_id(data, "globex-migration")
    titles = [m["title"] for m in globex["milestones"]["overdue"]]
    assert "Staging cutover dry-run" in titles
    overdue = next(m for m in globex["milestones"]["overdue"] if m["title"] == "Staging cutover dry-run")
    assert overdue["days_overdue"] == 9  # due 2026-12-05, asof 2026-12-14


def test_milestone_percentages(data):
    assert _by_id(data, "acme-claims")["milestones"]["pct"] == 60        # 3 of 5
    assert _by_id(data, "globex-migration")["milestones"]["pct"] == 40   # 2 of 5
    assert _by_id(data, "initech-chatbot")["milestones"]["pct"] == 25    # 1 of 4


def test_attention_list_includes_red_engagement(data):
    ids = {a["id"] for a in data["attention"]}
    assert "initech-chatbot" in ids  # red + high-severity blocker + overdue
    assert "globex-migration" in ids  # overdue milestone
    assert "acme-claims" not in ids   # green, on track, no overdue, no high blocker


def test_attention_reasons_name_the_cause(data):
    initech = next(a for a in data["attention"] if a["id"] == "initech-chatbot")
    joined = " ".join(initech["reasons"])
    assert "status red" in joined
    assert "high-severity blocker" in joined


def test_blockers_aggregated_and_sorted_by_severity(data):
    assert data["blockers"], "expected aggregated blockers"
    assert data["blockers"][0]["severity"] == "high"  # high sorts first
    highest = data["blockers"][0]
    assert highest["age_days"] is not None and highest["age_days"] > 0


def test_upcoming_within_window(data):
    # Globex production cutover is due 2026-12-20 — within 14 days of asof.
    upcoming = {(m["engagement"], m["title"]) for m in data["upcoming_milestones"]}
    assert ("Globex Platform Migration", "Production cutover") in upcoming


def test_engagements_sorted_red_first(data):
    assert data["engagements"][0]["status"] == "red"


def test_rollup_rejects_nondir(tmp_path):
    f = tmp_path / "x.yaml"
    f.write_text("name: X")
    with pytest.raises(ValueError):
        rollup(f)


def test_asof_override_changes_overdue(data):
    # With an earlier asof, the globex dry-run (due 2026-12-05) is not yet overdue.
    early = rollup(SAMPLES, asof="2026-12-01")
    globex = next(e for e in early["engagements"] if e["id"] == "globex-migration")
    assert globex["milestones"]["overdue"] == []
