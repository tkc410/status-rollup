"""The key safety test: the customer update must not leak internal content.

initech-chatbot carries blunt internal_notes ("customer POC is slipping", "exec sponsor has
disengaged", negative margin) and blocker internals. Those must appear in the internal exec summary
and must NOT appear in the customer-facing update — the whole point of the two renderers.
"""
from pathlib import Path

import pytest

from statusrollup import customer_update, find_engagement, internal_summary, rollup

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples" / "engagements"

# Substrings that are internal-only and must never reach a customer.
INTERNAL_FRAGMENTS = [
    "exec sponsor has disengaged",
    "customer POC is slipping",
    "Margin is already negative",
    "escalation call",
    "No API credentials",            # blocker internal detail
    "undocumented format",           # blocker internal detail
    "Scope keeps expanding",         # internally-framed risk
]


@pytest.fixture(scope="module")
def data():
    return rollup(SAMPLES)


@pytest.fixture(scope="module")
def initech(data):
    e = find_engagement(data, "initech-chatbot")
    assert e is not None
    return e


def test_internal_summary_contains_the_blunt_truth(data, initech):
    md = internal_summary(data)
    # The internal notes and blockers are present in the internal view.
    for frag in initech["internal_notes"]:
        assert frag in md
    assert "No API credentials" in md
    assert "Internal notes (do not share)" in md


def test_customer_update_excludes_all_internal_notes(initech):
    md = customer_update(initech)
    for note in initech["internal_notes"]:
        assert note not in md, f"internal note leaked into customer update: {note!r}"


def test_customer_update_excludes_known_internal_fragments(initech):
    md = customer_update(initech)
    for frag in INTERNAL_FRAGMENTS:
        assert frag not in md, f"internal fragment leaked into customer update: {frag!r}"


def test_customer_update_has_no_blocker_or_risk_sections(initech):
    md = customer_update(initech).lower()
    assert "blocker" not in md
    assert "internal note" not in md
    # blocker owners / blame should not surface
    assert "initech it" not in md


def test_customer_update_still_reports_progress(initech):
    md = customer_update(initech)
    # Customer-safe content is still present and useful.
    assert "status update" in md.lower()
    assert "Next steps" in md
    assert any(h in md for h in initech["highlights"])
    assert "25%" in md  # milestone progress


def test_boundary_holds_for_every_engagement(data):
    # No engagement's customer update may contain any of its own internal notes.
    for e in data["engagements"]:
        md = customer_update(e)
        for note in e["internal_notes"]:
            assert note not in md, f"{e['id']}: internal note leaked: {note!r}"
