"""Deterministic rollup of per-engagement status entries.

No network, no LLM; pyyaml (the inputs are YAML) plus the standard library only, so it runs the same
in the browser via Pyodide. Given a directory of per-engagement status files it returns a plain dict:
a RAG portfolio rollup, milestone progress with overdue/upcoming lists, aggregated blockers and risks
with ages, and the "attention" list — the engagements a manager must act on.

"today" is fixed for reproducibility: pass ``asof`` explicitly, else an ``asof:`` field in a status
file is used, else ``DEFAULT_ASOF`` (the date the bundled samples are pinned to).
"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import yaml

# The bundled samples are pinned to this date so overdue/upcoming milestones are reproducible.
DEFAULT_ASOF = date(2026, 12, 14)
UPCOMING_WINDOW_DAYS = 14

RAG = ("green", "yellow", "red")
_RAG_RANK = {"green": 0, "yellow": 1, "red": 2}
_SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
_IMPACT_RANK = {"high": 0, "medium": 1, "low": 2}
_LIKELIHOOD_RANK = {"high": 0, "medium": 1, "low": 2}


def _as_date(value) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip())


def _norm(value, default="") -> str:
    return str(value).strip() if value is not None else default


def _rag(status: str) -> str:
    s = _norm(status).lower()
    return s if s in RAG else "yellow"


def load_engagements(path) -> list[dict]:
    """Parse every ``*.yaml`` / ``*.yml`` file in ``path`` into a list of raw engagement dicts.

    Each gets an ``id`` (the file stem). Sorted by file name for a deterministic order.
    """
    root = Path(path)
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    out = []
    for f in sorted(root.iterdir()):
        if f.suffix.lower() not in (".yaml", ".yml") or not f.is_file():
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise ValueError(f"{f.name}: expected a mapping at the top level")
        data.setdefault("id", f.stem)
        out.append(data)
    return out


def _resolve_asof(engagements: list[dict], asof) -> date:
    if asof is not None:
        return asof if isinstance(asof, date) and not isinstance(asof, datetime) else _as_date(asof)
    for e in engagements:
        if e.get("asof"):
            return _as_date(e["asof"])
    return DEFAULT_ASOF


def _milestones(raw: list, today: date) -> dict:
    milestones = raw or []
    total = len(milestones)
    done = sum(1 for m in milestones if m.get("done"))
    pct = round(100 * done / total) if total else 0
    overdue, upcoming, completed = [], [], []
    for m in milestones:
        title = _norm(m.get("title"))
        due = _as_date(m.get("due"))
        entry = {"title": title, "due": due.isoformat() if due else None}
        if m.get("done"):
            completed.append(entry)
            continue
        if due is None:
            continue
        delta = (due - today).days
        if delta < 0:
            overdue.append({**entry, "days_overdue": -delta})
        elif delta <= UPCOMING_WINDOW_DAYS:
            upcoming.append({**entry, "days_until": delta})
    overdue.sort(key=lambda m: -m["days_overdue"])
    upcoming.sort(key=lambda m: m["days_until"])
    return {"total": total, "done": done, "pct": pct,
            "completed": completed, "overdue": overdue, "upcoming": upcoming}


def _age_days(since, today: date):
    d = _as_date(since)
    return (today - d).days if d else None


def _engagement(raw: dict, today: date) -> dict:
    status = _rag(raw.get("status"))
    ms = _milestones(raw.get("milestones"), today)

    blockers = []
    for b in raw.get("blockers") or []:
        sev = _norm(b.get("severity"), "medium").lower()
        blockers.append({
            "text": _norm(b.get("text")),
            "severity": sev,
            "owner": _norm(b.get("owner")),
            "since": _norm(b.get("since")) or None,
            "age_days": _age_days(b.get("since"), today),
        })
    blockers.sort(key=lambda b: (_SEVERITY_RANK.get(b["severity"], 1), -(b["age_days"] or 0)))

    risks = []
    for r in raw.get("risks") or []:
        risks.append({
            "text": _norm(r.get("text")),
            "likelihood": _norm(r.get("likelihood"), "medium").lower(),
            "impact": _norm(r.get("impact"), "medium").lower(),
        })
    risks.sort(key=lambda r: (_IMPACT_RANK.get(r["impact"], 1), _LIKELIHOOD_RANK.get(r["likelihood"], 1)))

    reasons = []
    if status == "red":
        reasons.append("status red")
    if ms["overdue"]:
        reasons.append(f"{len(ms['overdue'])} overdue milestone(s)")
    high = [b for b in blockers if b["severity"] == "high"]
    if high:
        reasons.append(f"{len(high)} high-severity blocker(s)")

    return {
        "id": _norm(raw.get("id")),
        "name": _norm(raw.get("name")) or _norm(raw.get("id")),
        "customer": _norm(raw.get("customer")),
        "owner": _norm(raw.get("owner")),
        "status": status,
        "summary": _norm(raw.get("summary")),
        "start_date": _norm(raw.get("start_date")) or None,
        "target_date": _norm(raw.get("target_date")) or None,
        "milestones": ms,
        "blockers": blockers,
        "risks": risks,
        "highlights": [_norm(h) for h in (raw.get("highlights") or []) if _norm(h)],
        "next_steps": [_norm(n) for n in (raw.get("next_steps") or []) if _norm(n)],
        # internal_notes are carried through the rollup so the internal summary can show them;
        # customer_update() in narrate.py drops them by construction.
        "internal_notes": [_norm(n) for n in (raw.get("internal_notes") or []) if _norm(n)],
        "needs_attention": bool(reasons),
        "attention_reasons": reasons,
    }


def rollup(path_or_engagements, asof=None) -> dict:
    """Compute the portfolio rollup from a directory path (or an already-loaded list of raw dicts)."""
    if isinstance(path_or_engagements, (str, Path)):
        raw_engagements = load_engagements(path_or_engagements)
    else:
        raw_engagements = list(path_or_engagements)

    today = _resolve_asof(raw_engagements, asof)
    engagements = [_engagement(r, today) for r in raw_engagements]
    engagements.sort(key=lambda e: (-_RAG_RANK[e["status"]], e["name"].lower()))

    counts = {k: sum(1 for e in engagements if e["status"] == k) for k in RAG}
    health = "red" if counts["red"] else ("yellow" if counts["yellow"] else "green")

    overdue_milestones, upcoming_milestones, blockers, risks = [], [], [], []
    for e in engagements:
        for m in e["milestones"]["overdue"]:
            overdue_milestones.append({"engagement": e["name"], "id": e["id"], **m})
        for m in e["milestones"]["upcoming"]:
            upcoming_milestones.append({"engagement": e["name"], "id": e["id"], **m})
        for b in e["blockers"]:
            blockers.append({"engagement": e["name"], "id": e["id"], **b})
        for r in e["risks"]:
            risks.append({"engagement": e["name"], "id": e["id"], **r})
    overdue_milestones.sort(key=lambda m: -m["days_overdue"])
    upcoming_milestones.sort(key=lambda m: m["days_until"])
    blockers.sort(key=lambda b: (_SEVERITY_RANK.get(b["severity"], 1), -(b["age_days"] or 0)))
    risks.sort(key=lambda r: (_IMPACT_RANK.get(r["impact"], 1), _LIKELIHOOD_RANK.get(r["likelihood"], 1)))

    attention = [{"id": e["id"], "name": e["name"], "customer": e["customer"],
                  "status": e["status"], "reasons": e["attention_reasons"]}
                 for e in engagements if e["needs_attention"]]

    return {
        "asof": today.isoformat(),
        "portfolio": {
            "total": len(engagements),
            "rag": counts,
            "health": health,
            "attention_count": len(attention),
        },
        "engagements": engagements,
        "attention": attention,
        "overdue_milestones": overdue_milestones,
        "upcoming_milestones": upcoming_milestones,
        "blockers": blockers,
        "risks": risks,
    }


def find_engagement(data: dict, engagement_id: str) -> dict | None:
    """Return the computed engagement whose id or name matches ``engagement_id`` (exact, case-folded)."""
    key = _norm(engagement_id).lower()
    for e in data["engagements"]:
        if e["id"].lower() == key or e["name"].lower() == key:
            return e
    return None


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(rollup(sys.argv[1] if len(sys.argv) > 1 else "samples/engagements"), indent=2, default=str))
