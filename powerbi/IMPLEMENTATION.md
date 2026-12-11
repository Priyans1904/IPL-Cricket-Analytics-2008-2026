# Power BI Desktop implementation

No PBIX is supplied. Run the Python pipeline before importing; outputs are local
and data availability is not a completeness guarantee. This model uses one-way
filters and deliberately separates batting and bowling player roles.

1. In Power BI Desktop choose **Home > Get data > Text/CSV**, select the CSVs
   `matches`, `innings`, `deliveries`, `wickets`, `players`, `teams`, `venues`,
   `seasons`, `team_summary`, `head_to_head`, `venue_team_summary`,
   `phase_summary`, `toss_summary`, `chase_summary` and `death_batting` in
   `data\final`, and choose **Transform Data**. Set match IDs to
   text in all four facts, season/innings/sequence and numeric flags to whole
   numbers, and match date to Date. Keep null names/venues as null. **Close &
   Apply**. Do not remove super-over rows: measures filter them.
2. In Power Query, right-click `players` > **Reference** twice and name the
   queries `Batter` and `Bowler`; each has a unique `player` column. Use
   `seasons` and `venues` as dimensions. Do not activate competing paths.
3. In Model view make one-to-many, single-direction relationships:
   `seasons[season]` → `matches[season]`; `venues[venue]` → `matches[venue]`;
   `matches[match_id]` → `deliveries[match_id]` and → `innings[match_id]`;
   `Batter[player]` → `deliveries[batter]`; `Bowler[player]` →
   `deliveries[bowler]`. Wickets require a unique delivery key: in Power Query
   add `delivery_key` to **both** `deliveries` and `wickets` using
   `Text.From([match_id]) & "|" & Text.From([innings]) & "|" & Text.From([delivery_seq])`.
   Connect `deliveries[delivery_key]` (1) → `wickets[delivery_key]` (*).
   Verify delivery keys are unique before creating the relationship. Create the
   `TeamMatch` bridge below, then connect `teams[team]` (1) →
   `TeamMatch[team]` (*) and `matches[match_id]` (1) →
   `TeamMatch[match_id]` (*), both single-direction.
4. Select **Modeling > New measure**, paste each expression in `measures.dax`
   separately, and format rates as decimal numbers. `DIVIDE` returns blank on
   zero denominator. `Dismissals` removes the batter filter on deliveries and
   applies selected player names directly to wicket events, so non-striker
   run-outs are included. These name-based relationships can conflate players;
   check registry IDs before using results as individual records.
5. Add a `seasons[season]` slicer. Player slicers affect delivery/wicket visuals,
   not the    match-count card, because relationships filter one way. Use team slicers with
   `TeamMatch` measures for season-aware team visuals. A team slicer does not
   filter the global match card or player facts; cross-filtering those requires
   additional role-aware measures. Pre-aggregated summaries do not respond to
   model slicers unless explicitly related. Cross-check totals with the CSVs.

## Team-match bridge

After importing `matches`, create **Get data > Blank query**, name it `TeamMatch`
and paste this into **Advanced Editor**. This creates one row per team per
match, retaining both sides for head-to-head analysis:

```powerquery
let
    Source = matches,
    Columns = Table.SelectColumns(Source, {"match_id", "team1", "team2", "winner"}),
    First = Table.RenameColumns(Columns, {{"team1", "team"}, {"team2", "opponent"}}),
    Second = Table.RenameColumns(Columns, {{"team2", "team"}, {"team1", "opponent"}}),
    Combined = Table.Combine({First, Second})
in
    Combined
```

Season filters reach this bridge via `matches`; team filters reach it from
`teams`. `Team Wins` includes a tie-break winner, matching the Python team
summary. Add `TeamMatch[opponent]` to a matrix for head-to-head analysis.

## Optional parameterized Power Query

Create a Text parameter `FinalFolder` containing the absolute path to the
`data\final` folder, without a trailing slash. In **Get data > Blank query >
Advanced Editor**, use the following for `matches`; duplicate and change the
filename for other tables, setting their types explicitly:

```powerquery
let
    Source = Csv.Document(File.Contents(FinalFolder & "\matches.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Headers,
        {{"match_id", type text}, {"season", Int64.Type}, {"date", type date}})
in
    Types
```

## Five report pages

Use background `#0B172A`, accent `#38B77A`, white text and accessible contrast.
Set page size 16:9; use consistent slicer placement, titles and definitions.

1. **IPL Overview**: match and regulation-run cards, matches by season, results
   by type; season and venue filters. Add a data-coverage warning.
2. **Batsman Analysis**: runs, average, strike rate, fours/sixes; ranking by
   batter; season trend; batter slicer and drill-through by batter.
3. **Bowler Analysis**: wickets, economy, legal balls; ranking and season
   trend; bowler slicer and drill-through. Use minimum-ball thresholds.
4. **Team Comparison**: `teams[team]`, team wins and win percentage, a
   `TeamMatch[opponent]` matrix, and venue/team wins using the bridge. Add season,
   team and venue slicers; venue filters the bridge via matches.
5. **Advanced Match Insights**: phase/over run rates, toss results, chase trends,
   death-over strike rates. Add tooltip pages for denominator and sample size.

For drill-through, create a detail page, add the relevant player to its
**Drill-through** well, enable **Keep all filters**, and add a back button. For
tooltips, create a tooltip-sized page, enable **Page information > Tooltip**, and
select it under each visual's tooltip settings. Add screenshots manually under
`screenshots` after validating visuals. Match-level totals, innings penalty runs,
and player measures use different grains; do not sum them indiscriminately.
