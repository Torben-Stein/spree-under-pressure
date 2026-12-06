.PHONY: audit lint test
# Phase 1+ will add: data, notebooks, site, report
audit: ## re-run the Phase 0 coverage audit
	uv run python scripts/audit_coverage.py
lint:
	uv run ruff check . && uv run ruff format --check .
test:
	uv run pytest
