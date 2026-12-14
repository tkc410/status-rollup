"""status-rollup: roll per-engagement status into an internal exec summary and customer-safe updates."""
from statusrollup.narrate import customer_update, internal_summary
from statusrollup.rollup import find_engagement, load_engagements, rollup

__all__ = ["rollup", "load_engagements", "find_engagement", "internal_summary", "customer_update"]
