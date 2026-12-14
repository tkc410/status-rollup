# Changelog

## 0.1.0
- Deterministic rollup of per-engagement status files: RAG portfolio health, milestone progress with
  overdue and upcoming lists, aggregated blockers and risks with ages, and the attention list.
- Two model-free renderers: a blunt internal exec summary and a customer-safe per-engagement update,
  with the internal/customer boundary enforced by construction.
- A Claude Code skill that writes both reports from the computed rollup, holding the same boundary.
- Browser view over the bundled sample engagements, with a RAG dashboard and a side-by-side of the
  internal vs. customer-safe view.
