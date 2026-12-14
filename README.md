# status-rollup

A forward-deployed engineering manager runs several customer engagements at once and has to report in
**two directions at the same time**: an honest **internal** exec summary for leadership (risks,
blockers, slips, who to lean on) and a **customer-safe** status update per engagement (progress, next
steps — and none of the internal laundry). status-rollup ingests structured per-engagement status
files and produces both, deterministically.

- **Deterministic rollup** (`statusrollup/rollup.py`): reads a directory of per-engagement YAML
  files and computes the RAG portfolio health, milestone % with overdue and upcoming (within 14 days)
  lists, blockers and risks aggregated and sorted by severity/impact with ages, and the **attention
  list** — the engagements that are red, have overdue milestones, or carry high-severity blockers.
  "today" is fixed (an `asof:` field or `--asof`) so the output is reproducible. pyyaml + standard
  library only; no network, no model.
- **Two renderers** (`statusrollup/narrate.py`): `internal_summary(rollup)` is blunt and complete —
  attention list first, then every engagement with blockers, risks, overdue milestones and internal
  notes. `customer_update(engagement)` is the customer-safe view of one engagement — progress,
  highlights, completed and upcoming milestones, next steps.
- **Claude Code skill** (`.claude/skills/status-rollup/`): runs the rollup, then has the model sharpen
  the prose inside the same structure and the same boundary.
- **Browser view** (`ui/`): a RAG dashboard and a side-by-side of the internal vs. customer-safe view
  over the bundled sample engagements, with no setup.

## The safety split

The one property that must never break: **internal-only content never reaches a customer.**
`internal_notes`, blockers, and internally-framed risks belong in the internal summary and must not
appear in a customer update. This is enforced **by construction**, not by filtering:
`customer_update()` reads *only* customer-safe fields and never touches `internal_notes`, `blockers`
or `risks`, so there is nothing to forget to strip. `tests/test_boundary.py` asserts it: the blunt
notes on the sample red account (`initech-chatbot`) appear in the internal summary and are absent from
its customer update.

## Use it

```
# in Claude Code: /status-rollup <dir>, or directly:
uv run python .claude/skills/status-rollup/run.py <dir> --internal              # internal exec summary
uv run python .claude/skills/status-rollup/run.py <dir> --customer "<name>"     # one customer update
uv run python .claude/skills/status-rollup/run.py <dir> --json                  # raw rollup

make test               # unit tests (rollup, boundary, UI)
make internal           # internal exec summary for the samples
make customer-initech   # customer-safe update for the red engagement (no internal notes)
make ui                 # browser view at http://127.0.0.1:8774
```

`<name>` matches an engagement's `name` or its file-stem `id` (case-insensitive). Pass `--asof
YYYY-MM-DD` to re-evaluate overdue/upcoming against a different "today"; otherwise an `asof:` field in
the files is used, else the built-in default (`2026-12-14`, the date the bundled samples are pinned
to).

## What it is not

It reads status files and prints; it does not run anything, change the files, or send them anywhere.
The `--internal` / `--customer` output is the model-free narrator — deliberately plain. In Claude Code
the skill's model-written version is sharper, but holds the exact same internal/customer boundary.

MIT licensed. The bundled engagements (ACME / Globex / Initech) are fictional.
