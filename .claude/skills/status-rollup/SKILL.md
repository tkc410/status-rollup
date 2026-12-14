---
name: status-rollup
description: Roll a directory of per-engagement status files up into an honest internal exec summary (risks, blockers, slips, attention list) AND a customer-safe status update (progress, next steps, no internal laundry). Use when reporting across several customer engagements in two directions at once, or when running /status-rollup on a directory of status files.
---

# status-rollup

A forward-deployed engineering manager runs several customer engagements at once and reports in **two
directions**: an honest internal exec summary for leadership, and a customer-safe update per
engagement. This skill computes the rollup deterministically, then has you (the model) sharpen the
prose — never the other way round.

## The safety property (read this first)

There is one boundary that must never break:

> **Internal-only content — `internal_notes`, blockers, and internally-framed risks — must never
> appear in a customer update.**

The deterministic code enforces this by construction: `customer_update()` reads *only* customer-safe
fields (summary, highlights, completed/upcoming milestones, next steps) and never touches
`internal_notes`, `blockers` or `risks`. When you write the polished customer version, you inherit the
same rule — do not reintroduce internal detail, blunt assessments, blame, margin/commercial notes, or
blocker specifics into a customer-facing update. If in doubt, leave it out. The internal summary is
where the blunt truth goes.

## 1. Run the deterministic rollup

Point it at a directory of per-engagement YAML status files:

```
uv run python .claude/skills/status-rollup/run.py <dir-of-yaml> --json > rollup.json
```

Each file is one engagement (fields: name, customer, owner, start_date, target_date, status
green/yellow/red, summary, milestones, blockers, risks, highlights, next_steps, internal_notes). The
tool computes: the RAG portfolio rollup and overall health, milestone % per engagement with overdue
and upcoming (within 14 days) lists, blockers/risks aggregated and sorted by severity/impact with
ages, and the **attention list** — the engagements that are red, or have overdue milestones, or
high-severity blockers.

"today" is fixed for reproducibility: an `asof:` field in the status files (the samples use
`2026-12-14`) or `--asof YYYY-MM-DD`; otherwise the built-in default date. pyyaml + standard library
only, so the numbers are reproducible and nothing leaves the machine.

## 2. Write the two reports

Follow `rollup_prompt.md`. Ground every statement in the rollup data; do not invent milestones,
dates, blockers or customers that are not there.

- **Internal exec summary** (`--internal`): portfolio RAG, the attention list first, then each
  engagement with blockers, risks, overdue milestones and internal notes. Blunt and complete.
- **Customer update** (`--customer <engagement>`): the customer-safe version of one engagement —
  progress, highlights, completed and upcoming milestones, next steps. Nothing internal.

For a quick, model-free version (CI, or when you just want the facts rendered):

```
uv run python .claude/skills/status-rollup/run.py <dir> --internal
uv run python .claude/skills/status-rollup/run.py <dir> --customer "Initech Support Chatbot"
```

That uses the built-in narrator (`statusrollup/narrate.py`). It is deliberately plain; your written
version should be sharper — within the same structure and the same internal/customer boundary.

## Notes

- `--json` raw rollup, `--internal` exec summary, `--customer <name>` one customer update; pick one.
- `<engagement>` matches an engagement's `name` or its file-stem `id` (case-insensitive).
- The browser demo (`ui/`) runs on the bundled `samples/engagements/`; the skill works on any directory.
- Safe to run on real status files: it only reads them and prints, never writes or sends anything.
