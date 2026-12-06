# Project brief: "Spree under Pressure" – a data story on the river Spree and the Lausitz coal transition

You are helping me build a public GitHub project that tells a data-driven story about how the river Spree (Lausitz section down to Berlin) has changed since 1990, how this connects to the decline and phase-out of lignite mining in the Lausitz, and what the trends suggest up to 2038 (the legal coal-exit deadline).

Read this whole brief before writing code. Work in phases and **stop for my review after Phase 0**.

---

## 1. Goals and audience

- **Audience:** informed public (curious readers, journalists, recruiters). Not a scientific paper. It should showcase strong, honest, beautiful data work.
- **Tone:** clear, plain language, careful about claims. We show developments and correlations with good annotations; we do **not** claim causal proof.
- **Me:** comfortable with Python and coding, **not** a hydrology expert. Explain domain concepts in plain language (glossary + short inline explanations).
- **Language:** English for code, notebooks, site and report.

## 2. Deliverables

1. **Public GitHub repository** with a reproducible pipeline.
2. **Narrative Jupyter notebooks**: the main analysis medium. Each notebook should be readable by a non-programmer: plain-language intro, "Key takeaways" box at top, code kept short (heavy logic lives in `src/`), charts with titles that state the finding.
3. **Interactive website on GitHub Pages**, built with **Quarto** from the notebooks (code folded by default), with Altair charts interactive and Leaflet maps.
4. **Static report** (DOCX and PDF) for Word/print use, also built with Quarto (use the `typst` format for PDF to avoid a LaTeX dependency). The report uses static exports (SVG/PNG) of the same charts.

## 3. Scope

- **Spatial:** the Spree from the Lausitz mining area (around the Spremberg reservoir / Talsperre Spremberg, include the Saxon Lausitz gauges if openly available) through Cottbus, the Spreewald, and down to Berlin (e.g. gauge Sophienwerder). Use relevant climate stations in the region.
- **Temporal:** 1990 to today. Forecast/outlook horizon: **2038**.
- **Parameters (first run: try all, then prioritise by data availability):**
  - Climate drivers: air temperature, precipitation, (potential) evapotranspiration / climatic water balance, drought indicators
  - Water quantity: discharge (primary!), water level, groundwater levels
  - Water temperature
  - Water quality: sulfate, iron, electrical conductivity (a useful continuous proxy for sulfate in the Spree; verify and explain), dissolved oxygen, pH
  - Mining: annual lignite production in the Lausitz, mine/plant closure events, pit lake flooding, mine footprints
- **Data policy:** **automated and reproducible downloads first.** Every dataset must be fetchable by a script. Manually curated reference tables (e.g. an events timeline, values digitised from a study) are allowed only as small, committed CSV/YAML files with a source citation per row.

## 4. Candidate data sources (verify each one – do not assume endpoints or formats)

I have not validated the exact endpoints. In Phase 0, check what is actually downloadable, which time ranges exist, file formats, and licences.

| Domain | Source | Notes |
|---|---|---|
| Climate | **DWD Climate Data Center** (opendata.dwd.de/climate_environment/CDC/) | Use the `wetterdienst` Python package. Candidate stations: Cottbus, Lindenberg, Berlin (Tempelhof/Dahlem/Brandenburg), Görlitz, Doberlug-Kirchhain. Also consider HYRAS gridded data for catchment averages. |
| Discharge / level (Brandenburg) | **LfU Brandenburg – hydrologie.brandenburg.de** (Auskunftsplattform Wasser / Pegelportal) | Spree gauges e.g. Spremberg, Cottbus, Leibsch UP, Beeskow UP, Große Tränke UP. Also groundwater wells. Licence dl-de/by-2.0. Find out whether long historical daily series are downloadable and how. |
| Discharge / level / quality (Berlin) | **Wasserportal Berlin** (wasserportal.berlin.de) | Historical series of discharge, water temperature, conductivity, pH, oxygen with download function. Note: water levels in Berlin are weir-controlled, so use **discharge**, not level, for low-flow analysis. |
| Live data | **PEGELONLINE REST API v2** (https://www.pegelonline.wsv.de/webservices/rest-api/v2) | Only the last ~30 days. Use for a "current situation" widget and optionally to archive snapshots via GitHub Actions going forward. Not for history. |
| Saxony (optional) | LfULG Sachsen / Landeshochwasserzentrum, iDA portal | Upper Spree gauges, if open and automatable. |
| Long-term water quality | **IGB FRED data portal** (fred.igb-berlin.de) | Spree long-term monitoring at Große Tränke and Neu Zittau, roughly 14-day sampling since 1988 (packages ~360, 361, 549, 550; verify). Likely includes sulfate. |
| Mining-related iron | **LMBV annual monitoring reports** on iron load in the Spree and Talsperre Spremberg (since 2012, PDFs on lmbv.de) | PDF table extraction (pdfplumber/camelot) is a **stretch goal**: only if it can be automated robustly. |
| Lignite production | **Statistik der Kohlenwirtschaft e.V.** (kohlenstatistik.de) | Annual production by mining region (Lausitz) since 1990 or earlier. Check for downloadable tables. |
| Geodata | Geoportal Brandenburg / GeoBroker, GeoSN Sachsen, OpenStreetMap, Copernicus EU-Hydro | River geometry, mine and pit-lake outlines, gauge locations. |
| Satellite (stretch) | Landsat / Sentinel-2 / JRC Global Surface Water | Growth of pit lakes (e.g. Cottbuser Ostsee). Only if feasible without paid accounts. |
| Scientific reference | **UBA Texte 90/2023 "Wasserwirtschaftliche Folgen des Braunkohleausstiegs in der Lausitz"** | Projections to 2100; reports that the Spree could carry locally up to ~75% less water in dry summer months after mine dewatering stops. Use as context and for comparison with our outlook (curated table with page citations). |

Also search for other open, automatable sources I may have missed (e.g. FGG Elbe water quality data portal, UFZ Dürremonitor, BfG/GRDC discharge data) and report them.

## 5. Phases

### Phase 0 – Scaffold and data audit (STOP afterwards for my review)
1. Set up the repo skeleton (section 6) with `uv`, a README, licence files, `.gitignore`.
2. Write `docs/data_audit.md`: for every candidate source, state whether it is reachable/automatable, the endpoint/method, parameters, stations, temporal coverage, resolution, licence and attribution text, known issues. Include a coverage chart (stations × years) built with Altair.
3. Propose the final station list and parameter list based on what is actually available.
4. Propose a curated **events timeline** (`data/reference/events.yaml`) with a source URL for each event. Candidates to verify (do not trust my dates; confirm each one): post-1990 collapse of Lausitz lignite production; founding of LMBV; the "braune Spree" iron issue gaining public attention (~2012); end of mining at Tagebau Cottbus-Nord (~2015); start of flooding of the Cottbuser Ostsee (~2019); Jänschwalde power-plant blocks moved to security standby (~2018/2019); Coal Phase-out Act KVBG (2020); end of mining at Tagebau Jänschwalde (~2023); drought years (2018, 2019, 2022 …); publication of the UBA study (2023).
5. **Stop and give me a summary** with open decisions.

### Phase 1 – Data pipeline
- One fetch module per source in `src/spree/fetch/`, idempotent, with caching, retries, polite rate limits, and a raw-data manifest (URL, timestamp, checksum).
- Cleaning/harmonisation in `src/spree/clean/`: consistent units, UTC/local time handling, daily and monthly aggregates, hydrological year (Nov–Oct) where useful, explicit flags for gaps and raw/unchecked data.
- Store processed data as **Parquet** (optionally queryable via DuckDB). `data/raw/` is gitignored; small processed/reference files may be committed if licences allow.
- A single entry point: `make data` (or `uv run python -m spree.pipeline`).
- Basic tests (pytest) for parsers and data sanity checks (value ranges, duplicates, coverage).

### Phase 2 – Narrative notebooks (`notebooks/`)
Suggested structure (adjust after the audit):
1. `00_the_river_and_the_region.ipynb`: map of the Spree, gauges, mines, pit lakes, Spreewald, Berlin (Leaflet via **folium**). Short primer on why mining affects a river (dewatering water pumped into the Spree, acid mine drainage, iron "Verockerung", sulfate).
2. `01_climate_since_1990.ipynb`: warming, precipitation, climatic water balance, drought years. Warming stripes–style chart, anomalies vs. the 1991–2020 reference period.
3. `02_how_much_water.ipynb`: discharge along the river, seasonal patterns, low-flow statistics (e.g. MNQ, days below thresholds), upstream vs. downstream comparison.
4. `03_a_warmer_river.ipynb`: water temperature trends, relationship with air temperature, days above ecologically relevant thresholds (explain them).
5. `04_water_quality.ipynb`: sulfate, iron, conductivity, oxygen; longitudinal profile along the river; seasonal and long-term changes.
6. `05_coal_in_numbers.ipynb`: Lausitz production since 1990, closures, timeline of the transition.
7. `06_connecting_the_dots.ipynb`: annotated multi-panel timelines (climate + discharge + quality + mining events), rolling correlations, a simple decomposition (STL) of discharge. Clearly explain confounders: reservoir management, pit-lake flooding taking water, climate, water transfers. No causal claims.
8. `07_outlook_2038.ipynb`: see Phase 2b.
Plus `glossary.md` (MQ, MNQ, Sümpfungswasser/mine dewatering, Talsperre, Verockerung, hydrological year, etc.).

### Phase 2b – Outlook to 2038 (honest forecasting)
- Trend detection: Mann-Kendall + Sen's slope (`pymannkendall`), with significance stated in plain language.
- Statistical extrapolation of key series (e.g. annual/summer discharge, water temperature, air temperature) to 2038 with uncertainty bands (e.g. ETS/SARIMAX via `statsmodels`, or bootstrapped linear trends). Keep models simple and explainable.
- **Important:** the end of mine dewatering is a structural break that historical trends cannot see. Add a transparent **what-if scenario** that removes the estimated mine-water share from summer discharge (using figures from the UBA study, cited), and compare our extrapolation against the UBA projections.
- Visually separate observed data, model extrapolation and scenario (different line styles + labels), and add a short "How to read this forecast" note.

### Phase 3 – Visual design, site and report
- **Altair custom theme** (`src/spree/viz/theme.py`, registered via the current Altair theme API): a distinctive, calm editorial look. Suggested concept: water blues as the main sequential palette, an **ochre/rust accent for iron and mining** (a visual nod to the "brown Spree"), warm oranges/reds for temperature, neutral greys for context. Use a clean open-source font (e.g. Inter or Source Sans 3), light gridlines, left-aligned titles stating the insight, subtitles with units and source, consistent annotation style for events (vertical rules + short labels). Check palettes for colour-blind safety and make sure charts still work in greyscale for print.
- Helper `save_figure(chart, name)` that exports every chart to `figures/` as SVG + PNG (via `vl-convert-python`) for the report, and keeps HTML interactivity for the site.
- **Leaflet maps** via folium (gauges with popups showing small sparklines or key stats, mine areas, pit lakes, river line). Provide a static map alternative for the report (geopandas/matplotlib).
- **Quarto project** (`_quarto.yml`): website rendering the notebooks (code-fold, table of contents, landing page with the 3–5 headline findings and a hero chart), plus `report/report.qmd` rendering to DOCX and PDF (Typst) with the static figures, a methods/data-sources section, and full attribution.
- Optional: a "current situation" box on the landing page using PEGELONLINE data refreshed by CI.

### Phase 4 – Automation
- GitHub Actions:
  1. CI: lint (ruff), tests, notebook execution check.
  2. Scheduled monthly data refresh → re-render → deploy to GitHub Pages.
- Cache raw downloads in the workflow; fail gracefully when a source is down (keep last good data, report in the build log).

## 6. Repository layout (proposal)

```
spree-lausitz/
├── README.md               # story summary, screenshots, how to run, data credits
├── LICENSE                 # MIT for code
├── LICENSE-content         # CC BY 4.0 for text and figures
├── pyproject.toml          # uv-managed
├── Makefile                # make data | make notebooks | make site | make report
├── _quarto.yml
├── index.qmd               # landing page
├── config/
│   ├── stations.yaml
│   └── sources.yaml
├── data/
│   ├── raw/                # gitignored
│   ├── processed/          # parquet
│   └── reference/          # curated, cited: events.yaml, uba_scenarios.csv
├── docs/
│   ├── data_audit.md
│   └── glossary.md
├── notebooks/              # 00_… to 07_…
├── src/spree/
│   ├── fetch/  clean/  analysis/
│   ├── viz/theme.py  viz/charts.py  viz/maps.py
│   └── pipeline.py
├── figures/                # exported SVG/PNG
├── report/report.qmd
├── tests/
└── .github/workflows/
```

## 7. Engineering conventions

- Python 3.12+, `uv`, type hints, docstrings, ruff formatting.
- Notebooks: short cells, narrative markdown between charts, no long code blocks; import functions from `src/spree`. Clear outputs before committing, or use a consistent execution policy via Quarto freeze. Choose one and document it.
- Every chart: title = finding, subtitle = what/where/unit, footer = source + licence.
- Data attribution page listing every source with its required licence text (e.g. dl-de/by-2.0, DWD terms).
- Commit in small, meaningful steps with descriptive messages.
- When something is uncertain (data gaps, unchecked raw data, methodological limits), say so in the notebook rather than hiding it.

## 8. What to do now

Start with **Phase 0**. Before scaffolding, ask me only if something blocks you (e.g. the repo name, or if a key source turns out to be unavailable). After Phase 0, stop and present: the data audit summary, the proposed stations/parameters, the events timeline draft, and a short list of decisions you need from me.
