.PHONY: map data refresh audit lint test
# Later phases will add: notebooks, site, report
data: ## build data/processed from cached or new downloads
	uv run python -m spree.pipeline
map: ## fetch OpenStreetMap outlines into data/reference
	uv run python -m spree.fetch.osm
refresh: ## the same, downloading everything again
	uv run python -m spree.pipeline --refresh
audit: ## re-run the Phase 0 coverage audit
	uv run python scripts/audit_coverage.py
lint:
	uv run ruff check . && uv run ruff format --check .
test:
	uv run pytest
