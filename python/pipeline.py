"""Run with: python -m python.pipeline --config config.json."""
import argparse
import hashlib
import json
import logging
from pathlib import Path

import pandas as pd

from python.ingest import read_matches
from python.transform import transform
from python.analysis import match_analysis
from python.reporting import write_charts
from python.sqlite_store import write_database

LOG = logging.getLogger("ipl")
ROOT = Path(__file__).resolve().parent.parent


class NoDataError(ValueError):
    """No match files were available for processing."""


def build_tables(config):
    matches, innings, deliveries, wickets = [], [], [], []
    for source, match_id, raw in read_matches(ROOT / config["raw_dir"]):
        m, i, d, w = transform(source, match_id, raw, config)
        if not config["season_start"] <= m["season"] <= config["season_end"]:
            LOG.warning("Outside configured season range: %s (%s); retained", match_id, m["season"])
        matches.append(m)
        innings.extend(i)
        deliveries.extend(d)
        wickets.extend(w)
    if not matches:
        raise NoDataError("No Cricsheet match files found in the configured raw directory; see README")
    if not deliveries:
        raise ValueError("Matches contain no deliveries; no analytics can be produced")
    m, i, d = (pd.DataFrame(x) for x in (matches, innings, deliveries))
    w = pd.DataFrame(wickets, columns=["match_id", "innings", "delivery_seq", "wicket_seq",
                                        "player_out", "player_out_source", "player_out_id",
                                        "kind", "bowler_wicket", "dismissal"])
    validate(m, i, d, w)
    return m, i, d, w


def validate(m, i, d, w):
    for frame, keys, label in (
        (m, ["match_id"], "match"), (i, ["match_id", "innings"], "innings"),
        (d, ["match_id", "innings", "delivery_seq"], "delivery"),
        (w, ["match_id", "innings", "delivery_seq", "wicket_seq"], "wicket"),
    ):
        if frame[keys].isna().any().any() or frame.duplicated(keys).any():
            raise ValueError(f"{label} keys are null or duplicated")
    if not set(d.match_id).issubset(set(m.match_id)):
        raise ValueError("Delivery references unknown match")
    ikeys = set(map(tuple, i[["match_id", "innings"]].to_numpy()))
    if not set(map(tuple, d[["match_id", "innings"]].to_numpy())).issubset(ikeys):
        raise ValueError("Delivery references unknown innings")
    dkeys = set(map(tuple, d[["match_id", "innings", "delivery_seq"]].to_numpy()))
    if not set(map(tuple, w[["match_id", "innings", "delivery_seq"]].to_numpy())).issubset(dkeys):
        raise ValueError("Wicket references unknown delivery")
    if not (d.batter_runs + d.extras == d.total_runs).all():
        raise ValueError("Delivery scores do not reconcile")
    if not (d.wides + d.noballs + d.byes + d.legbyes + d.penalty == d.extras).all():
        raise ValueError("Delivery extras do not reconcile")
    if not (d.legal_ball == ((d.wides == 0) & (d.noballs == 0)).astype(int)).all():
        raise ValueError("Invalid legal-ball flag")
    if not (d.batter_ball == (d.wides == 0).astype(int)).all():
        raise ValueError("Invalid batter-ball flag")
    if not (d.bowler_runs == d.batter_runs + d.wides + d.noballs).all():
        raise ValueError("Invalid bowler-runs calculation")
    if not w.bowler_wicket.isin([0, 1]).all() or not w.dismissal.isin([0, 1]).all():
        raise ValueError("Invalid wicket flags")
    sequences = d.groupby(["match_id", "innings"]).delivery_seq.agg(["min", "max", "count"])
    if not ((sequences["min"] == 1) & (sequences["max"] == sequences["count"])).all():
        raise ValueError("Delivery sequence has gaps")


def make_analytics(m, i, d, w, config):
    # Official aggregate performance excludes super overs; raw facts retain them.
    reg = d[d.super_over == 0].copy()
    wicket_fact = w.merge(d[["match_id", "innings", "delivery_seq", "bowler", "super_over", "season"]],
                          on=["match_id", "innings", "delivery_seq"], validate="many_to_one")
    wr = wicket_fact[wicket_fact.super_over == 0]
    batting = reg.groupby("batter", as_index=False).agg(
        runs=("batter_runs", "sum"), balls=("batter_ball", "sum"),
        fours=("boundary_four", "sum"), sixes=("boundary_six", "sum"),
        matches=("match_id", "nunique"))
    outs = wr.groupby("player_out")["dismissal"].sum()
    batting["dismissals"] = batting.batter.map(outs).fillna(0).astype(int)
    batting["average"] = batting.runs.div(batting.dismissals.replace(0, float("nan")))
    batting["strike_rate"] = 100 * batting.runs.div(batting.balls.replace(0, float("nan")))
    innings_batting = reg.groupby(["match_id", "innings", "batter"], as_index=False).agg(runs=("batter_runs", "sum"), balls=("batter_ball", "sum"))
    consistency = innings_batting.groupby("batter").runs.agg(["max", "mean", "std", "count"])
    batting = batting.merge(consistency.rename(columns={"max": "highest", "mean": "mean_innings_runs",
                                                        "std": "innings_runs_stddev", "count": "innings_batted"}),
                            left_on="batter", right_index=True)
    bowling = reg.groupby("bowler", as_index=False).agg(
        runs_conceded=("bowler_runs", "sum"), legal_balls=("legal_ball", "sum"),
        matches=("match_id", ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             ""
                             "nunique"))
    bw = wr.groupby("bowler")["bowler_wicket"].sum()
    bowling["wickets"] = bowling.bowler.map(bw).fillna(0).astype(int)
    bowling["economy"] = 6 * bowling.runs_conceded.div(bowling.legal_balls.replace(0, float("nan")))
    bowling["average"] = bowling.runs_conceded.div(bowling.wickets.replace(0, float("nan")))
    # Purple cap: top wicket-taker per season (regulation overs only)
    season_wickets = wr.groupby(["season", "bowler"], as_index=False)["bowler_wicket"].sum()
    season_wickets = season_wickets.rename(columns={"bowler_wicket": "wickets"})
    # For each season, pick the bowler with the most wickets (ties broken by fewer runs conceded)
    season_runs = reg.groupby(["season", "bowler"], as_index=False)["bowler_runs"].sum()
    season_wickets = season_wickets.merge(season_runs, on=["season", "bowler"])
    season_wickets = season_wickets.sort_values(["season", "wickets", "bowler_runs"],
                                                ascending=[True, False, True])
    purple_cap = season_wickets.groupby("season", as_index=False).first()
    purple_cap = purple_cap.rename(columns={"bowler": "player", "bowler_runs": "runs_conceded"})
    purple_cap = purple_cap[["season", "player", "wickets", "runs_conceded"]]
    # Orange cap: top run-scorer per season (regulation overs only)
    season_batting = reg.groupby(["season", "batter"], as_index=False).agg(
        runs=("batter_runs", "sum"), balls=("batter_ball", "sum"),
        fours=("boundary_four", "sum"), sixes=("boundary_six", "sum"))
    season_batting["strike_rate"] = 100 * season_batting.runs.div(
        season_batting.balls.replace(0, float("nan")))
    # Ties broken by higher strike rate, then player name for determinism
    season_batting = season_batting.sort_values(
        ["season", "runs", "strike_rate", "batter"],
        ascending=[True, False, False, True])
    orange_cap = season_batting.groupby("season", as_index=False).first()
    orange_cap = orange_cap.rename(columns={"batter": "player"})
    orange_cap = orange_cap[["season", "player", "runs", "balls", "fours", "sixes", "strike_rate"]]
    totals = reg.groupby(["match_id", "innings"], as_index=False).agg(
        delivery_runs=("total_runs", "sum"), legal_balls=("legal_ball", "sum"), deliveries=("delivery_seq", "size"))
    scores = i.merge(totals, on=["match_id", "innings"], how="left", validate="one_to_one")
    for col in ("delivery_runs", "legal_balls", "deliveries"):
        scores[col] = scores[col].fillna(0).astype(int)
    scores["total_runs"] = scores.delivery_runs + scores.penalty_pre + scores.penalty_post
    coverage = pd.DataFrame({"season": range(config["season_start"], config["season_end"] + 1)})
    counts = m.groupby("season").size().rename("matches")
    coverage["matches"] = coverage.season.map(counts).fillna(0).astype(int)
    coverage["status"] = coverage.matches.map(lambda n: "present; completeness unverified" if n else "missing")
    names = pd.concat([m.team1, m.team2]).dropna().drop_duplicates().sort_values()
    teams = pd.DataFrame({"team": names.to_list()})
    players = pd.DataFrame({"player": sorted(set(d.batter.dropna()) | set(d.bowler.dropna()) | set(d.non_striker.dropna()) | set(w.player_out.dropna()))})
    venues = pd.DataFrame({"venue": sorted(m.venue.dropna().unique())})
    seasons = pd.DataFrame({"season": sorted(m.season.unique())})
    phases = reg.assign(phase=pd.cut(reg.over, bins=[0, 6, 15, 20, float("inf")],
                                     labels=["powerplay", "middle", "death", "beyond_20"]))
    phase = phases.groupby(["season", "phase"], observed=True, as_index=False).agg(
        runs=("total_runs", "sum"), legal_balls=("legal_ball", "sum"))
    phase["run_rate"] = 6 * phase.runs.div(phase.legal_balls.replace(0, float("nan")))
    return {"matches": m, "innings": scores, "deliveries": d, "wickets": w,
            "players": players, "teams": teams, "venues": venues, "seasons": seasons,
            "batting_summary": batting, "bowling_summary": bowling,
            "batting_innings": innings_batting, "phase_summary": phase, "coverage": coverage,
            "purple_cap": purple_cap, "orange_cap": orange_cap}


def run(config_path):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    report_dir = ROOT / config["report_dir"]
    report_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "data" / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    for name, metadata in manifest.items():
        path = ROOT / config["raw_dir"] / name
        if path.exists() and metadata.get("sha256"):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest.lower() != metadata["sha256"].lower():
                raise ValueError(f"Source hash mismatch: {path}; update provenance after confirming the source")
    try:
        m, i, d, w = build_tables(config)
    except NoDataError:
        coverage = pd.DataFrame({"season": range(config["season_start"], config["season_end"] + 1)})
        coverage["matches"] = 0
        coverage["status"] = "missing"
        coverage.to_csv(report_dir / "coverage.csv", index=False)
        (report_dir / "data_quality.json").write_text(json.dumps({
            "error": "No match files found; existing final datasets may be stale",
            "missing_seasons": coverage.season.tolist()
        }, indent=2), encoding="utf-8")
        raise
    tables = make_analytics(m, i, d, w, config)
    tables.update(match_analysis(m, tables["innings"], d))
    final = ROOT / config["final_dir"]
    final.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(final / f"{name}.csv", index=False)
    try:
        with pd.ExcelWriter(report_dir / "summary.xlsx", engine="openpyxl") as writer:
            for name in ("coverage", "batting_summary", "bowling_summary", "team_summary",
                         "phase_summary", "toss_summary", "chase_summary", "purple_cap", "orange_cap"):
                tables[name].to_excel(writer, sheet_name=name[:31], index=False)
    except (OSError, PermissionError) as exc:
        LOG.warning("Could not write Excel summary: %s", exc)
    coverage = tables["coverage"]
    unusual_overs = d.groupby(["match_id", "innings", "over"], as_index=False).legal_ball.sum()
    unusual_overs = unusual_overs[unusual_overs.legal_ball > 6]
    quality = {
        "matches": len(m), "innings": len(i), "deliveries": len(d), "wicket_events": len(w),
        "missing_seasons": coverage.loc[coverage.matches == 0, "season"].tolist(),
        "coverage_note": "Presence does not prove completeness; compare against an authoritative fixture list.",
        "matches_without_deliveries": sorted(set(m.match_id) - set(d.match_id)),
        "source_declared_missing_matches": int((m.source_missing != "[]").sum()),
        "missing_venue_matches": int(m.venue.isna().sum()),
        "overs_with_more_than_six_legal_balls": len(unusual_overs),
        "over_count_note": "Reported for review, not discarded; umpire miscounts can occur.",
        "sources_without_manifest": [p.name for p in (ROOT / config["raw_dir"]).iterdir()
                                     if p.is_file() and p.name != ".gitkeep" and p.name not in manifest],
        "score_reconciliation": "delivery batter plus extras and extras breakdown verified; innings totals include non-delivery penalty runs; independent scorecards not supplied",
    }
    (report_dir / "data_quality.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    coverage.to_csv(report_dir / "coverage.csv", index=False)
    unusual_overs.to_csv(report_dir / "unusual_overs.csv", index=False)
    write_charts(tables, report_dir / "charts")
    write_database(tables, final / "ipl_analytics.sqlite")
    LOG.info("Processed %s matches, %s deliveries; missing seasons: %s", len(m), len(d), quality["missing_seasons"])
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(args.config)
    except (ValueError, KeyError, OSError) as exc:
        LOG.error("Pipeline failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
