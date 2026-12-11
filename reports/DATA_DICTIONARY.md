# Data contract and methodology

The pipeline reads Cricsheet JSON 1.x or **Original CSV** per-match files, directly
or in ZIP archives, from `data/raw`. Ashwin CSV and arbitrary flattened CSV are
not supported. File stems are match IDs; duplicate IDs across formats fail rather
than silently override records. JSON format:
https://cricsheet.org/format/json/; Original CSV:
https://cricsheet.org/format/csv_original/. Input originals are never modified.
ZIPs include their own attribution and licence notices. Manually supplied files
should be documented in `data/source_manifest.json` with source URL, download
time, SHA-256 and licence; unknown sources are reported.

## Tables

All tables in `data/final` are UTF-8 CSVs. Grain and important columns:

| Table | Grain | Fields |
|---|---|---|
| matches | match_id | date, season, source_season, teams and original names, venue, toss, winner, result, stage, source, source_missing |
| innings | match_id + innings | teams, super_over, penalty_pre/post, delivery_runs, legal_balls, deliveries, total_runs |
| deliveries | match_id + innings + delivery_seq | over (one-based), actual_delivery, teams, source/standardized player names and IDs, run/extras components, ball flags and boundary flags |
| wickets | delivery key + wicket_seq | dismissed player, original name/ID, kind, bowler_wicket, dismissal |
| players, teams, venues, seasons | one distinct displayed value | dimensions, not universal identity registries |
| batting_innings | match, innings, batter | runs, balls; regulation innings only |
| batting_summary, bowling_summary | displayed player name | aggregate regulation performance |
| orange_cap | season | player (top run-scorer), runs, balls, fours, sixes, strike_rate; ties by strike rate then name; regulation only |
| purple_cap | season | player (top wicket-taker), wickets, runs_conceded; ties by fewer runs conceded; regulation only |
| phase_summary | season + phase | runs and legal balls |
| coverage | configured season | match count and presence status, not proof of completeness |

Names are whitespace-normalized and mapped via `config.json`, while source names
remain in facts. Team aliases deliberately combine renamed franchises; change the
mapping if historical branding is needed. Player aliases are empty by default.
Cricsheet registry IDs are retained when available, but summary grouping currently
uses names: identical names may refer to different people, and different aliases
for one person may split records. Review IDs before player comparisons.

Season uses the calendar year of the first match date, not the first year of
Cricsheet's potentially cross-year season label (for example 2007/08); the raw
label is retained. For a season spanning calendar years, this convention can split
the competition. Super overs are retained and flagged, but excluded from
performance aggregates. An abandoned/no-result match remains in matches, even
without innings; no-result matches are excluded from decided-match win rates.
An eliminator or bowl-out winner is retained alongside `result = tie`.
Team decided-match win rates count those tie-break winners; chase summaries
exclude ties because a tie-break win is not a successful regulation chase.
Chase denominators require a recorded regulation second innings and a direct
winner. Reduced-overs results are retained and not adjusted.

## Cricket definitions

- Total runs = batter runs + extras; innings total additionally includes pre/post
  penalty runs. Delivery and extras totals are internally reconciled; there is no
  independent published-scorecard reconciliation.
- Legal balls exclude wides and no-balls. Batter balls exclude wides but include
  no-balls. Bowler runs = batter runs + wides + no-balls, excluding byes,
  leg-byes and penalty runs.
- Bowler wickets: bowled, caught, caught and bowled, lbw, stumped, hit wicket.
  Run outs and other non-bowler dismissals are not bowler wickets. Retired hurt
  and retired not out are not dismissals; retired out is.
- Batting average = runs / dismissals; strike rate = 100 * runs / balls faced.
  Economy = 6 * runs conceded / legal balls. Undefined denominators produce
  blank values, not zero. A boundary is a 4/6 not marked non-boundary.
- Phase labels use one-based overs 1–6, 7–15, 16–20; later overs are separated.
  Reduced-overs and historical playing-condition differences are not adjusted.
- Match and innings totals may include incomplete records. Actual delivery labels
  can repeat after wides/no-balls, so unique sequence numbers are used as keys.

Comparisons are descriptive, not causal. Team selection, opposition, venue,
weather, regulation changes, interrupted matches, sample size and incomplete
coverage can confound results. “Pressure” means death overs, not a measured
psychological state. Statistical uncertainty is not estimated.
An over containing more than six legal balls is reported for review, not
silently removed; umpires can miscount overs.
