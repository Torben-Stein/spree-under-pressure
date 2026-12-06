.PHONY: report clear site map data refresh audit lint test
data: ## build data/processed from cached or new downloads
	uv run python -m spree.pipeline
site: ## build the website into _site (runs every notebook; needs `make data`)
	QUARTO_PYTHON=$(CURDIR)/.venv/bin/python quarto render --no-execute-daemon; s=$$?; \
	uv run python scripts/clear_outputs.py; exit $$s
report: ## build the Word report into report/_output (refreshes figures first)
	uv run python scripts/run_notebooks.py
	cd report && QUARTO_PYTHON=$(CURDIR)/.venv/bin/python quarto render report.qmd --to docx --no-execute-daemon
clear: ## remove notebook outputs before committing
	uv run python scripts/clear_outputs.py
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
