"""Turn the computed rollup into Markdown — in two directions, with a hard boundary between them.

``internal_summary(rollup)`` is the blunt exec view: portfolio RAG, the attention list first, then
every engagement with its blockers, risks, overdue milestones and internal notes. Nothing is hidden.

``customer_update(engagement)`` is the customer-facing view of ONE engagement: progress, highlights,
completed and upcoming milestones, next steps. It is customer-safe *by construction* — it never reads
``internal_notes``, ``blockers`` or ``risks`` from the engagement, so internal detail cannot leak into
it. That exclusion is the key property the tests assert (test_boundary.py).

These are the deterministic stand-ins used by the browser demo and the tests. In Claude Code the skill
asks the model to sharpen the prose within the same structure (see rollup_prompt.md); the headings
match so the two are interchangeable, and the customer/internal split is identical.
"""
from __future__ import annotations

_RAG_LABEL = {"green": "GREEN", "yellow": "YELLOW", "red": "RED"}


def _rag_line(counts: dict) -> str:
    return f"{counts['green']} green · {counts['yellow']} yellow · {counts['red']} red"


def internal_summary(data: dict) -> str:
    """Blunt internal exec summary. Includes internal_notes, blockers and risks."""
    p = data["portfolio"]
    L = []
    L.append("# Internal status rollup (exec summary)\n")
    L.append(f"_As of {data['asof']}. Internal only — not for customers._\n")
    L.append(f"**Portfolio health: {_RAG_LABEL[p['health']]}** across {p['total']} engagement(s) "
             f"— {_rag_line(p['rag'])}.\n")

    L.append("## Needs attention\n")
    if data["attention"]:
        L.append("The engagements to act on now, worst first:\n")
        for a in data["attention"]:
            where = f" ({a['customer']})" if a["customer"] else ""
            L.append(f"- **{a['name']}**{where} — {_RAG_LABEL[a['status']]}: {', '.join(a['reasons'])}")
    else:
        L.append("- Nothing flagged — no red engagements, overdue milestones or high-severity blockers.")
    L.append("")

    if data["overdue_milestones"]:
        L.append("## Overdue milestones\n")
        for m in data["overdue_milestones"]:
            L.append(f"- **{m['engagement']}** — {m['title']} (due {m['due']}, {m['days_overdue']} day(s) overdue)")
        L.append("")

    L.append("## Engagements\n")
    for e in data["engagements"]:
        ms = e["milestones"]
        where = f" — {e['customer']}" if e["customer"] else ""
        owner = f" · owner: {e['owner']}" if e["owner"] else ""
        L.append(f"### {e['name']}{where} — {_RAG_LABEL[e['status']]}\n")
        if e["summary"]:
            L.append(e["summary"] + "\n")
        meta = []
        if e["target_date"]:
            meta.append(f"target {e['target_date']}")
        meta.append(f"milestones {ms['done']}/{ms['total']} ({ms['pct']}%)")
        L.append(f"_{' · '.join(meta)}{owner}_\n")

        if ms["overdue"]:
            L.append("**Overdue:**")
            for m in ms["overdue"]:
                L.append(f"- {m['title']} (due {m['due']}, {m['days_overdue']} day(s) overdue)")
            L.append("")
        if e["blockers"]:
            L.append("**Blockers:**")
            for b in e["blockers"]:
                age = f", {b['age_days']}d old" if b["age_days"] is not None else ""
                who = f", owner {b['owner']}" if b["owner"] else ""
                L.append(f"- [{b['severity']}] {b['text']}{who}{age}")
            L.append("")
        if e["risks"]:
            L.append("**Risks:**")
            for r in e["risks"]:
                L.append(f"- {r['text']} (likelihood {r['likelihood']}, impact {r['impact']})")
            L.append("")
        if e["internal_notes"]:
            L.append("**Internal notes (do not share):**")
            for n in e["internal_notes"]:
                L.append(f"- {n}")
            L.append("")
    return "\n".join(L).rstrip() + "\n"


def customer_update(engagement: dict) -> str:
    """Customer-safe update for ONE engagement.

    Reads only customer-safe fields: summary, highlights, milestones (completed/upcoming) and
    next_steps. It deliberately never touches ``internal_notes``, ``blockers`` or ``risks`` — the
    customer-safe guarantee is structural, not a filter that could be forgotten.
    """
    e = engagement
    ms = e["milestones"]
    L = []
    title = e["name"] or "Engagement"
    L.append(f"# {title} — status update\n")
    where = e["customer"] or ""
    header = f"_Prepared for {where}._\n" if where else ""
    if header:
        L.append(header)

    L.append("## Where things stand\n")
    L.append((e["summary"] or "Work is progressing; see milestones and next steps below.") + "\n")
    if ms["total"]:
        L.append(f"Overall progress: **{ms['pct']}%** of planned milestones complete "
                 f"({ms['done']} of {ms['total']}).\n")

    if e["highlights"]:
        L.append("## Recent highlights\n")
        for h in e["highlights"]:
            L.append(f"- {h}")
        L.append("")

    if ms["completed"]:
        L.append("## Completed milestones\n")
        for m in ms["completed"]:
            due = f" ({m['due']})" if m["due"] else ""
            L.append(f"- {m['title']}{due}")
        L.append("")

    if ms["upcoming"]:
        L.append("## Coming up next\n")
        for m in ms["upcoming"]:
            due = f" — due {m['due']}" if m["due"] else ""
            L.append(f"- {m['title']}{due}")
        L.append("")

    if e["next_steps"]:
        L.append("## Next steps\n")
        for n in e["next_steps"]:
            L.append(f"- {n}")
        L.append("")

    return "\n".join(L).rstrip() + "\n"
