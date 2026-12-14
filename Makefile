RUN := uv run python
SKILL := $(RUN) .claude/skills/status-rollup/run.py
SAMPLES := samples/engagements

.PHONY: test internal customer-initech ui clean

test:               ## unit tests for the rollup, the boundary, and the browser view
	uv run pytest -q

internal:           ## model-free internal exec summary for the sample engagements
	$(SKILL) $(SAMPLES) --internal

customer-initech:   ## customer-safe update for the red engagement (no internal notes)
	$(SKILL) $(SAMPLES) --customer "Initech Support Chatbot"

ui:                 ## browser view -> http://127.0.0.1:8774
	$(RUN) ui/server.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
