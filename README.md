# Spree under Pressure

A data story about how the river Spree changed between the Lausitz mining area and Berlin
since 1990, how that relates to the lignite phase-out, and what trends suggest up to 2038.

**Status: Phase 2 (notebooks).** `notebooks/00`, `01`, `02` and `07` need `make data`.
Map outlines: © OpenStreetMap contributors, ODbL (`data/reference/map.geojson`).
Notebooks are committed without outputs.

- Project brief: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md)
- Data audit: [docs/data_audit.md](docs/data_audit.md)
- Events timeline (draft): [data/reference/events.yaml](data/reference/events.yaml)

## Run

Requires [uv](https://docs.astral.sh/uv/). `uv sync --managed-python` installs Python 3.12+ and dependencies.
`make data` builds `data/processed/*.parquet`; `make refresh` downloads everything again.
Processed files are not committed while two source licences are unconfirmed.
`make site` builds the website into `_site/` (needs [Quarto](https://quarto.org)); notebooks run on every render,
and their outputs are cleared again afterwards (`make clear` does only that).
`make report` builds the Word report into `report/_output/`.
`make audit` re-downloads the audited series and redraws the coverage chart.

We describe developments and correlations. We do not claim causal proof.

## Licence

Code: MIT ([LICENSE](LICENSE)). Text and figures: CC BY 4.0 ([LICENSE-content](LICENSE-content)).
Source data keep their own licences, listed in the data audit.
