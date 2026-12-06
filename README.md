# Spree under Pressure

A data story about how the river Spree changed between the Lausitz mining area and Berlin
since 1990, how that relates to the lignite phase-out, and what trends suggest up to 2038.

**Status: Phase 0 (scaffold and data audit).** No analysis results yet.

- Project brief: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md)
- Data audit: [docs/data_audit.md](docs/data_audit.md)
- Events timeline (draft): [data/reference/events.yaml](data/reference/events.yaml)

## Run

Requires [uv](https://docs.astral.sh/uv/). `uv sync --managed-python` installs Python 3.12+ and dependencies.
`make audit` re-downloads the audited series and redraws the coverage chart.

We describe developments and correlations. We do not claim causal proof.

## Licence

Code: MIT ([LICENSE](LICENSE)). Text and figures: CC BY 4.0 ([LICENSE-content](LICENSE-content)).
Source data keep their own licences, listed in the data audit.
