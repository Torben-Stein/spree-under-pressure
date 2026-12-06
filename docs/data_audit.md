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
| LfU water-quality stations (WGMN) | Yes, CSV, rolling ~2 years | Not checked per file | Use; archive forward |
| LfU APW (groundwater, river chemistry) | Not shown | dl-de/by-2.0 on the chemistry page | **Gap: no scripted export found** |
| IGB FRED Spree series | **No, contact-gated** | – | Ask IGB |
| FGG Elbe FIS | Not tested beyond start page | Click-through terms | Needs your decision |
| Saxony (LfULG) | **No**, download needs login; iDA is a JS app | – | Skip; use Spreewitz |
| PEGELONLINE | Yes, REST | Not checked | Live widget only |
| CAMELS-DE 1.1.0 (Zenodo) | Yes, one 2.2 GB ZIP | CC BY 4.0 | Cross-check; Spree gauges not confirmed |
| LMBV iron reports | PDF tables detected | Not checked | Stretch |
| UFZ drought monitor | Yes, historical ZIP | Not checked | Optional |
| UBA Texte 90/2023 | PDF | Not checked | Curated table with pages |
| OSM via Overpass | Failed (406, then 502) | Not checked | Use Geofabrik extract |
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
  APW (interactive), IGB FRED (contact), FGG Elbe (terms click), LMBV and LfU PDFs (annual).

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
| Temperature, conductivity, oxygen, pH | Sophienwerder, Rahnsdorf (Berlin); WGMN Spremberg, Neuhausen, Leibsch, Beeskow (recent only) |
| Sulfate | Rahnsdorf, Baumschulenweg, Sophienwerder |
| Iron | Sophienwerder (continuous from 1994); other Berlin stations only where sampled |

## Proposed parameters

1. **Keep:** discharge, air temperature, precipitation, evapotranspiration/water balance, lignite output,
   water temperature (Berlin), sulfate and conductivity (Berlin).
2. **Secondary:** oxygen, pH, iron at Sophienwerder; drought index.
3. **Out of scope:** upstream sulfate and iron (decision 1).
4. **Drop unless solved:** groundwater levels, pit-lake satellite growth.

Level is omitted from analysis (weirs). Conductivity as sulfate proxy must be tested on Berlin pairs first.

## Decisions
1. **29 Nov 2026:** Sulfate and iron are limited to Berlin. Consequence: notebook 04 cannot show a longitudinal
   profile from the mining area to Berlin for these two, and must say so. Iron is mostly retained or
   settles upstream (reported for the Spremberg reservoir by LMBV), so Berlin iron does not represent the
   "brown Spree"; that part of the story rests on events and cited reports.

## Not done
- No dataset beyond those in `coverage.csv` was downloaded in full or quality-checked.
- Licences marked "not checked" or "none found" need resolving before publishing processed data.
