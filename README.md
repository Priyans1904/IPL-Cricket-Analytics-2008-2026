# IPL Cricket Analytics | 2008–2026

An auditable data-analyst portfolio: original ball-by-ball files → validated
cricket facts → descriptive analysis → SQLite, Streamlit, MySQL and Power BI reporting. The goal
is to compare players, teams, venues, toss outcomes and scoring phases without
claiming causal effects or inventing missing matches. No PBIX is included;
Power BI Desktop and a MySQL server are required for those manual stages.

## Data source, licence and coverage

Primary source: [Cricsheet IPL downloads](https://cricsheet.org/downloads/),
[JSON format](https://cricsheet.org/format/json/) and
[Original CSV format](https://cricsheet.org/format/csv_original/). Cricsheet
match data is licensed under the [Open Data Commons Attribution License 1.0](https://cricsheet.org/licensing/).
Credit Cricsheet and retain original licence notices when sharing outputs.
See `data/source_manifest.json` for the downloaded archive's URL, date, hash and
licence. Raw data and derived data are excluded from Git, not redistributed here.

The local archive obtained on 2026-12-06 contained **1,243 matches**, with
records in each requested calendar year. That means no requested year was empty;
it **does not prove any season is complete**. Compare against an independent,
authoritative fixture list before making completeness claims. An independently
verified published scorecard is not included; reconciliation is internal.
Outputs reflect the source version and will change when refreshed.

## Architecture and folders

```
Cricsheet ZIP / per-match JSON or Original CSV
    -> python.ingest -> python.transform -> validation
    -> data/final CSV + SQLite -> Streamlit / notebook / MySQL / Power BI
                      -> Excel, coverage, quality JSON and charts
```

| Folder | Purpose |
|---|---|
| `data/raw` | Original downloads/manual files; never modified by the pipeline |
| `data/processed` | Reserved for optional intermediate artifacts |
| `data/final` | Generated fact, dimension and analysis CSVs and SQLite snapshot |
| `notebooks` | Executable exploratory analysis across seven subjects |
| `python` | Ingestion, transformations, validation, reporting, MySQL loader |
| `sql` | MySQL 8 schema, staging envelope, views, 32 analytical queries |
| `powerbi` | Manual model instructions, DAX measures and five page specifications |
| `reports` | Data dictionary, and generated quality reports, Excel and charts |
| `screenshots` | Place screenshots here after building a real report |
| `tests` | Automated unit and integration checks |

`config.json` controls paths, seasons and name aliases. Paths are relative to
the project root unless absolute. `PROJECT_PROGRESS.md` records implementation
and external verification status. `reports/DATA_DICTIONARY.md` describes every
table, source-name retention, assumptions and limitations.

## Installation and execution (Windows PowerShell)

Open a terminal in the project folder. Use Python 3.11 or newer. If you already
have a virtual environment, use it rather than overwriting it.

```powershell
# Only create .venv if it does not already exist:
python -m venv .venv
# Install the libraries listed in requirements.txt into that environment:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The commands above create an isolated Python environment and install Pandas,
NumPy, plotting, database, notebook, Excel and test libraries. For this
workspace `.venv` already exists, so skip the first command. You can instead use
your current Python interpreter (`python -m pip install -r requirements.txt`)
and replace `.\.venv\Scripts\python.exe` below with `python`.

1. Download [the official IPL JSON ZIP](https://cricsheet.org/downloads/ipl_json.zip)
   and place it at `data\raw\ipl_json.zip`. The pipeline reads the ZIP directly.
   Alternatively, place individual Cricsheet JSON/Original CSV match files or
   an Original CSV ZIP in `data\raw`. Do **not** put both formats for the same
   match there: duplicate match IDs fail explicitly. Ashwin CSV is not supported.
2. Record each downloaded or manually supplied file's URL, download date, SHA-256
   and licence in `data/source_manifest.json`. Compute a hash with
   `Get-FileHash data\raw\ipl_json.zip -Algorithm SHA256`. The checked-in
   manifest records the archive obtained for this project; a later download may
   differ. Verify the new source and update its manifest hash and date before
   processing, rather than ignoring a mismatch. Preserve any licence notices.
3. Run:

```powershell
.\.venv\Scripts\python.exe -m python.pipeline
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jupyter notebook notebooks\ipl_eda.ipynb
```

The first command validates input and generates tables under `data\final`,
`reports\generated\coverage.csv`, `data_quality.json`, `unusual_overs.csv`,
`summary.xlsx`, and navy/green charts. The second runs tests. The third starts
Jupyter; run notebook cells from top to bottom. If no data is available, the
pipeline writes a missing-season coverage report and fails explicitly. If a
run fails, previous outputs can remain and may be stale; inspect the error and
rerun successfully before using them. Unusual overs are flagged, not discarded.

## Streamlit dashboard and SQLite

The pipeline creates `data\final\ipl_analytics.sqlite` from the same generated
tables as the CSV files. It replaces the SQLite snapshot only after all tables
have been written successfully. Rerun the pipeline after refreshing the source;
if a run fails, the previous snapshot may be stale. The sidebar displays its
creation time in UTC.

Start the dashboard from the project root:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

Open the local URL printed by Streamlit. Overview, batting, bowling, Orange Cap,
Purple Cap and team pages display calculated statistics; **All datasets** provides paginated,
searchable access to every generated table and a CSV download of the current
page. SQLite is local and requires no MySQL server or credentials. The dashboard
does not use generative AI; figures come from the snapshot. Its coverage and
methodology caveats still apply, and the snapshot is not independent verification
of official records. MySQL remains an optional separate reporting destination.

## KPIs and analytical methods

Regulation player metrics exclude super overs; match and delivery facts retain
them. Legal balls exclude wides and no-balls; batter balls exclude wides but
include no-balls. Bowler runs exclude byes, leg-byes and penalty runs. Bowler
wickets exclude run-outs and other non-bowler dismissals. Average = runs /
dismissals; strike rate = 100 × runs / balls faced; economy = 6 × runs conceded
/ legal balls. A zero denominator produces a blank, not zero. Innings totals
include non-delivery penalty runs. Powerplay = overs 1–6, middle = 7–15, death
= 16–20. See the dictionary for tie-breaks, boundaries, team aliases, player
identity, missing values, win-rate denominators and season-year mapping.

The notebook explores tournament trends, batting, bowling, teams, venues, toss
and overs. Tables additionally cover team head-to-head, venue/team results,
chasing and death-over batting. “Pressure” is an operational death-over proxy,
not observed psychology; venue advantage is descriptive and is not a causal
home-effect estimate. Compare sample sizes and consider opposition, conditions,
regulation changes, interruptions, player identity ambiguity and missing matches.

### Example findings from the local source snapshot

In the 2026-12-06 download, regulation-only aggregation yielded 9,336 runs for
V Kohli and 233 bowler-credited wickets for YS Chahal. These are dataset-derived
examples, not independently verified official career records. Names are grouped
by their displayed form, not reliably deduplicated player IDs. Re-run the
pipeline and inspect the generated summaries for current results. The quality
report flags four overs with more than six recorded legal balls for review;
they were retained rather than “corrected” without evidence.

## MySQL 8

Install/start MySQL 8 separately. Create an empty database named `ipl_analytics`
using your MySQL administration tool. From PowerShell, with the MySQL client on
PATH, run (the `-p` flag prompts for the password):

```powershell
Get-Content -Raw sql\schema.sql | mysql -u YOUR_USER -p ipl_analytics
```

Set the connection string **only in your current shell**; URL-encode special
characters in the password. Never commit it, put it in `config.json`, or share
shell history containing it. Replace the placeholders locally:

```powershell
$env:MYSQL_URL = 'mysql+pymysql://YOUR_USER:YOUR_PASSWORD@localhost:3306/ipl_analytics'
.\.venv\Scripts\python.exe -m python.load_mysql
Remove-Item Env:\MYSQL_URL
```

The loader requires the schema and generated CSVs; it replaces the specified
project tables in one transaction, so use a dedicated database. It does not
load the optional `staging_records` envelope. Dimensions and normalized match,
innings, delivery and wicket tables support `fact_match` and `fact_delivery`
views; this is a role-aware analytical model rather than a fully materialized
star. `sql/analysis.sql` contains 32 MySQL 8 reports. For example:

```sql
SELECT batter, runs, balls, ROUND(100 * runs / NULLIF(balls, 0), 2) AS strike_rate
FROM batting_totals WHERE balls >= 200 ORDER BY strike_rate DESC LIMIT 20;
```

The schema, loader and all 32 queries were executed locally against MySQL 8.4.
Check your server and user permissions before running them elsewhere.

## Power BI and screenshots

Follow `powerbi/IMPLEMENTATION.md` for exact import, Power Query, relationships,
DAX and the five pages: IPL Overview, Batsman Analysis, Bowler Analysis, Team
Comparison and Advanced Match Insights. `powerbi/measures.dax` contains measures.
Power BI Desktop is needed to create and validate a PBIX; none is claimed here.
After creating and checking the report, save screenshots in `screenshots` and
add links here. No dashboard screenshots are currently provided.

## Reproducibility and GitHub

Refresh by obtaining an updated archive, updating its provenance/hash and
rerunning the pipeline and tests. Empty seasons are detected, but completeness
is not inferred. Generated data, ZIPs, PBIX files, credentials, environments
and screenshots are ignored by `.gitignore`; review data licensing before
sharing anything. Initialize a repository only when ready:
`git init`, then review `git status` and stage only files intended for GitHub.
Do not upload credentials or restricted data.
