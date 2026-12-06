# Data audit (Phase 0)

Audited 29 November 2026 by fetching from each source. Coverage numbers come from
`scripts/audit_coverage.py` ([coverage.csv](coverage.csv)); they count days with a value, not data quality.

![Coverage by station and year](figures/coverage.png)

Interactive version: [figures/coverage.html](figures/coverage.html)

## Verdict per source

| Source | Automatable? | Licence found | Verdict |
|---|---|---|---|
| DWD Climate Data Center | Yes, plain files | CC BY 4.0 | **Use** |
| LfU Pegelportal Brandenburg | Yes, page parsing | dl-de/zero-2-0 linked in imprint | **Use (core)** |
| Wasserportal Berlin | Yes, CSV by POST | **None found** | **Use, clarify licence** |
| Statistik der Kohlenwirtschaft | Yes, XLSX | **None found** | **Use, clarify licence** |
| LfU water-quality stations (WGMN) | Yes, CSV, rolling ~2 years | Not checked per file | Dropped for now (decision 12) |
| LfU APW (groundwater, river chemistry) | Not shown | dl-de/by-2.0 on the chemistry page | **Gap: no scripted export found** |
| IGB FRED Spree series | **No, contact-gated** | – | Not used (decision 5) |
| FGG Elbe FIS | Session forms; export not tested | Restrictive terms, accepted | **Not used**: Spree data are Berlin only (decision 6) |
| Saxony (LfULG) | **No**, download needs login; iDA is a JS app | – | Skip; use Spreewitz |
| PEGELONLINE | Yes, REST | Not checked | Live widget only |
| CAMELS-DE 1.1.0 (Zenodo) | Yes, one 2.2 GB ZIP | CC BY 4.0 | Cross-check; Spree gauges not confirmed |
| LMBV iron reports | PDF tables detected | Not checked | Stretch |
| UFZ drought monitor | Yes, historical ZIP | Not checked | Optional |
| UBA Texte 90/2023 | PDF | Not checked | Curated table with pages |
| OSM via Overpass | Yes (29 Nov 2026; earlier attempts failed) | ODbL (confirmed on openstreetmap.org/copyright) | **Use**: `data/reference/map.geojson` |
| Brandenburg INSPIRE WFS | Not confirmed | Not checked | Open |
| HYRAS grids | Directory listed | CC BY 4.0 (DWD) | Optional |

## Details

### DWD
- `…/CDC/observations_germany/climate/daily/kl/{historical,recent}/` ZIPs. Missing value -999.
- Checked daily temperature and precipitation at eight stations. Cottbus, Lindenberg, Tempelhof and Görlitz
  are essentially complete from 1990; Lübben-Blumenfelde starts Oct 1991, Kubschütz has a 1998 gap,
  Hoyerswerda starts 2010.
- `derived_germany/soil/daily/historical/` station list includes Cottbus, Tempelhof, Görlitz and
  Doberlug-Kirchhain; evapotranspiration files themselves not yet downloaded.
- `grids_germany/daily/hyras_de/` and monthly `evapo_p`, `drought_index` exist. `wetterdienst` 0.203.0
  resolves; not exercised.
- Attribution: "Data basis: Deutscher Wetterdienst" (exact wording to be checked in the DWD terms PDF).

### LfU Pegelportal Brandenburg (discharge)
- `messstelle.php?fgid=6&pkz=<id>&thema=q_graph`. Each page (~7 MB) embeds full daily level and discharge
  from 1 Nov 1990 to yesterday, with a status per value (`Geprüft`/`Ungeprüft`).
- It is page parsing, not an API: the site layout could change. Phase 1 needs parser tests and a saved fallback.
- **Trap 1:** level and discharge arrays share the name `dataTaW` (level first).
- **Trap 2:** Spreewitz and Beeskow contain extra points at non-midnight hours. At Spreewitz these are the next
  day's value with a drifting hour (2005–2020). Keep only midnight points.
- Last year with >99 % checked values: Spremberg and Cottbus 2025, Leibsch UP 2024, Bräsinchen and Hohenbinde
  2023, Lübben and Beeskow 2022, **Spreewitz 2017**. Later values are raw.
- The daily series starts Nov 1990, so calendar 1990 is mostly missing. Use hydrological years from 1991.
- Spreewitz is a Saxon gauge shown by Brandenburg; whether the licence covers it is unconfirmed.
- Große Tränke UP has no discharge download here, nor at Berlin. Hohenbinde, downstream, has discharge.
- The APW link "Download Tageswerte" opens an interactive diagram; a documented export API was not found.

### Wasserportal Berlin
- `POST station.php?anzeige=d&station=<id>&thema=<odf|ows|owt|olf|oph|oog>&sreihe=tw&smode=c&sdatum=DD.MM.YYYY`;
  request format taken from the open-source KWB-R `wasserportal` client. ISO-8859-1, decimal comma, missing -777.
- Discharge: Sophienwerder since 1990 (latest valid value 22 Sep 2026); Rahnsdorf only since 2016.
  Discharge at Sophienwerder before 1998 was reportedly estimated from water-level slope (search result, not
  checked in the PDF): a possible break.
- Daily water temperature, conductivity, oxygen, pH: Sophienwerder since 1990, Rahnsdorf since Nov 1995.
- Grab samples (`thema=opq`): sulfate at Baumschulenweg and Rahnsdorf through most of 1990–2026,
  Sophienwerder from 1994; Jannowitzbrücke has large gaps before 2006. Iron is patchy except at
  Sophienwerder (1994–). Units and methods may differ between years; check before plotting.
- `wasserportal.berlin.de/impressum.php` states copyright only. Other Berlin datasets use dl-de/zero-2-0, but
  I could not confirm that for this data.

### Water quality in Brandenburg: the main gap
- WGMN stations (Spremberg, Neuhausen, Leibsch, Beeskow) offer hourly CSVs for the current and previous year
  (Spremberg file: 31 Dec 2024–13 Nov 2026, temperature and conductivity). Observation at Spremberg began 2018.
- `Spree.xlsx` on the LfU "Monitoring Flussgebiet Spree" page is an empty stub (one cell).
- Long sulfate and iron series **upstream of Berlin** are therefore not yet scriptable. Sources that hold them:
  APW (interactive), IGB FRED (contact), LMBV and LfU PDFs (annual).

### IGB FRED
- Packages 360/361/549/550 describe 14-day sampling since 1988. The master file in package 860
  (`Spree_master_Datensammler.xlsx`) says "To access file, please get in touch with the contact person".
  The one open file there (`meta_analytic_cab.xlsx`) is methods metadata. I did not try to get around the gate.

### Mining
- `Braunkohlenfoerderung.xlsx`: Lausitz annual output, 1990 to 2025 (34.6 Mt). File path is dated 2025/03 but
  contents are current; discover the link from the page rather than hard-coding it.

### UBA Texte 90/2023: correction to the brief
- The study says mine water is **about 50 % of the Spree's flow at Cottbus on average and about 75 % in dry summer
  months** (p. 24). The phrase "up to 75 % less water locally" is from the UBA **press release**. These are not
  the same claim, and the scenario in notebook 07 should use the share and cite p. 24.

## Proposed stations

| Role | Stations |
|---|---|
| Discharge, upstream to downstream | Spreewitz (raw after 2020), Spremberg, Bräsinchen, Cottbus, Lübben, Leibsch UP, Beeskow UP, Hohenbinde, Sophienwerder |
| Climate | Görlitz, Cottbus, Lindenberg, Berlin-Tempelhof; Kubschütz and Doberlug-Kirchhain as checks |
| Temperature, conductivity, oxygen, pH | Sophienwerder, Rahnsdorf (Berlin) |
| Sulfate | Rahnsdorf, Baumschulenweg, Sophienwerder |
| Iron | Sophienwerder (continuous from 1994); other Berlin stations only where sampled |

## Proposed parameters

1. **Keep:** discharge, air temperature, precipitation, evapotranspiration/water balance, lignite output,
   water temperature (Berlin), sulfate and conductivity (Berlin).
2. **Secondary:** oxygen, pH, iron at Sophienwerder; drought index.
3. **Out of scope:** upstream sulfate and iron (decision 1).
4. **Dropped for now:** groundwater levels, pit-lake satellite growth (decision 2).

Level is omitted from analysis (weirs). Conductivity as sulfate proxy must be tested on Berlin pairs first.

## Decisions
1. **29 Nov 2026:** Sulfate and iron are limited to Berlin. Consequence: notebook 04 cannot show a longitudinal
   profile from the mining area to Berlin for these two, and must say so. Iron is mostly retained or
   settles upstream (reported for the Spremberg reservoir by LMBV), so Berlin iron does not represent the
   "brown Spree"; that part of the story rests on events and cited reports.

2. **29 Nov 2026:** Proposed stations and parameters approved. Groundwater levels and satellite pit-lake growth
   are dropped for now.
3. **29 Nov 2026:** Spreewitz stays. Raw years are flagged; licence to be confirmed before publishing.
4. **29 Nov 2026:** Torben will ask Wasserportal Berlin and Statistik der Kohlenwirtschaft about licences. Until
   they reply, downloads are scripted but their data are not committed or published. Deferred: no emails
   for now, so these data wait and the openly licensed sources (DWD, then LfU discharge) come first.
5. **29 Nov 2026:** IGB FRED will not be asked; the series is not used.
6. **29 Nov 2026: FGG Elbe.** Torben accepted the terms (no passing data to third parties, no commercial use,
   name the source, send publications to the FGG Elbe office). Guest access was then opened to list stations.
   The portal's Spree entries are Sophienwerder (km 0.6: 25,451 values), Sophienwerder gauge (5,550) and
   "FB Spree" (315). All 31,316 Spree values equal the total listed for Berlin, so there is nothing upstream.
   No measurements were downloaded and no fetcher was built; if they are used later, they stay uncommitted.

7. **29 Nov 2026:** "Brown Spree" is marked by the founding of the "Klare Spree" alliance, shown as 2012.
8. **29 Nov 2026:** Events without a confirmed day show only the year.
9. **29 Nov 2026:** Whether 2022 counts as a drought event is decided from our own data in Phase 2.
   Result: added as `drought_2022`. UBA Texte 90/2023 (p. 29) also names 2022 as a dry summer; ranks are ours.
10. **29 Nov 2026:** Notebook 07 uses the UBA mine-water share at Cottbus (p. 24), not the press-release phrase.
11. **29 Nov 2026:** Sophienwerder discharge before 1998 is kept and flagged as a possible break; trends are run with
    and without it. The reported cause is still unchecked.

12. **29 Nov 2026:** WGMN stations are dropped for now: only about two years of data, and the endpoint was not
    written down in Phase 0.

## Found while building the pipeline (Phase 1)
- **Berlin sensor faults:** conductivity of 2–21 µS/cm, oxygen of 864 and 869 mg/l on 1 Mar 2023, and water
  temperature below -0.5 °C. They stay in `daily.parquet`, flagged `implausible`, and are left out of `monthly.parquet`.
- The limits are ours. They catch impossible values only, not drift or small errors.
- FAO grass evapotranspiration starts in 1991, so the climatic water balance does too.
- WGMN is not in the pipeline (decision 12).

- **Hohenbinde** is listed by LfU on the Müggelspree section, so it may not see the whole river. Leibsch UP has the
  same limit. Notebook 02 says so.
- **Cottbus** page carried a fault notice on 29 Nov 2026.

- **Cross-check:** our hydrological-year 2018 values equal UBA Table 24 (p. 120): Bräsinchen MQ 11.66, NQ 5.89;
  Leibsch UP MQ 9.15, NQ 1.42 m³/s.
- **UBA and 2038:** mine-water discharge is expected to fall until 2040, fall clearly in 2040–2070 and end after 2070
  (p. 24). Removing the whole share is an undated illustration, not a projection. Notebook 07 says so.
- `data/reference/uba_scenarios.csv` was copied by hand from pp. 24 and 120 and checked against Table 25 (p. 123).

## Not done
- No dataset beyond those in `coverage.csv` was downloaded in full or quality-checked.
- Licences marked "not checked" or "none found" need resolving before publishing processed data.
