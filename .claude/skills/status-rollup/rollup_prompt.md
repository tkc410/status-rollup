# Writing the two reports (for the model)

You have `rollup.json` from `run.py` — the deterministic rollup of every engagement. Write sharper
prose than the built-in narrator, but stay inside the computed facts and the internal/customer
boundary. Never invent engagements, customers, milestones, dates, blockers or numbers that are not in
the rollup.

## The boundary — non-negotiable

`internal_notes`, blockers, and internally-framed risks are **internal only**. They belong in the
internal exec summary and must **never** appear, paraphrased or softened, in a customer update. The
deterministic `customer_update()` drops them by construction; when you write the polished customer
version you must keep that line. No blame, no commercial/margin notes, no "the customer is slipping",
no blocker internals, no internal risk framing. If something is awkward to say to the customer, it
goes in the internal summary, not the customer update.

## Internal exec summary (`--internal`)

For leadership. Order:

1. **Portfolio health** — one line: overall RAG and the green/yellow/red counts, as of the `asof` date.
2. **Needs attention** — the attention list, worst first. For each, say *why* (red, overdue
   milestones, high-severity blockers) and what you need from whom. This is the part they read.
3. **Per engagement** — for each: status, a one-line read, milestone progress, overdue milestones,
   blockers (with severity, owner, age), risks, and the internal notes. Be blunt and complete.

Ground every claim in the rollup. Flag what you are unsure of instead of guessing.

## Customer update (`--customer <name>`) — one engagement

For the customer. Confident, specific, honest about progress — but customer-safe. Order:

1. **Where things stand** — the summary and overall milestone progress (%).
2. **Recent highlights** — concrete wins.
3. **Completed milestones** and **Coming up next** (upcoming within the window).
4. **Next steps** — what happens next, including anything you need from the customer, framed as a
   shared action rather than blame.

Say nothing about internal_notes, blockers' internal detail, or internally-framed risk. If a slip
must be acknowledged, state the revised plan, not the internal reason.

## Rules

- Facts first, judgement on top — the deterministic rollup is the gate; you polish within it.
- Keep it skimmable. Cite the engagement by name.
- When unsure whether something is customer-safe, leave it out of the customer update.
