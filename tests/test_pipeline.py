import json
import pandas as pd
import pytest

from python.pipeline import build_tables, make_analytics, run
from tests.test_transform import sample


def test_pipeline_coverage_super_over_and_ratios(tmp_path):
    source = sample()
    source["innings"].append({"team": "B", "super_over": True, "overs": [
        {"over": 0, "deliveries": [{"batter": "C", "non_striker": "D", "bowler": "X",
          "runs": {"batter": 6, "extras": 0, "total": 6}}]}]})
    (tmp_path / "1.json").write_text(json.dumps(source))
    config = {"raw_dir": str(tmp_path), "team_aliases": {"Old": "New"}, "player_aliases": {},
              "season_start": 2023, "season_end": 2025}
    m, i, d, w = build_tables(config)
    tables = make_analytics(m, i, d, w, config)
    assert len(d) == 4 and d.super_over.sum() == 1
    assert "C" not in set(tables["batting_summary"].batter)
    assert list(tables["coverage"].matches) == [0, 1, 0]
    player = tables["batting_summary"].set_index("batter").loc["A"]
    assert player.runs == 4 and player.balls == 2 and player.dismissals == 1
    assert tables["innings"].loc[0, "total_runs"] == 10
    # Orange cap: A is the only regulation batter in 2024 (super-over C excluded)
    orange = tables["orange_cap"]
    assert list(orange.columns) == ["season", "player", "runs", "balls", "fours", "sixes", "strike_rate"]
    assert len(orange) == 1
    holder = orange.iloc[0]
    assert holder.season == 2024 and holder.player == "A"
    assert holder.runs == 4 and holder.balls == 2 and holder.fours == 1 and holder.sixes == 0
    assert holder.strike_rate == 200.0


def test_empty_source_is_explicit(tmp_path):
    config = {"raw_dir": str(tmp_path)}
    with pytest.raises(ValueError, match="No Cricsheet"):
        build_tables(config)


def test_missing_source_writes_coverage_before_failing(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    config = {"raw_dir": str(raw), "report_dir": str(tmp_path / "reports"),
              "final_dir": str(tmp_path / "final"), "season_start": 2024,
              "season_end": 2025, "team_aliases": {}, "player_aliases": {}}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="No Cricsheet"):
        run(path)
    coverage = pd.read_csv(tmp_path / "reports" / "coverage.csv")
    assert coverage.matches.tolist() == [0, 0]


def test_zero_dismissals_and_legal_balls_are_undefined(tmp_path):
    source = sample()
    balls = source["innings"][0]["overs"][0]["deliveries"][:1]
    balls[0]["wickets"] = []
    source["innings"][0]["overs"][0]["deliveries"] = balls
    (tmp_path / "1.json").write_text(json.dumps(source))
    config = {"raw_dir": str(tmp_path), "team_aliases": {}, "player_aliases": {},
              "season_start": 2024, "season_end": 2024}
    tables = make_analytics(*build_tables(config), config)
    assert pd.isna(tables["batting_summary"].iloc[0].average)
    assert pd.isna(tables["batting_summary"].iloc[0].strike_rate)
    assert pd.isna(tables["bowling_summary"].iloc[0].economy)


def test_orange_cap_tie_broken_by_strike_rate(tmp_path):
    # Two batters score 4 runs in the same season; the faster scorer wins.
    source = sample()
    source["innings"][0]["overs"][0]["deliveries"] = [
        {"batter": "A", "non_striker": "N", "bowler": "X",
         "runs": {"batter": 4, "extras": 0, "total": 4}},
        {"batter": "B", "non_striker": "N", "bowler": "X",
         "runs": {"batter": 4, "extras": 0, "total": 4}},
        {"batter": "B", "non_striker": "N", "bowler": "X",
         "runs": {"batter": 0, "extras": 0, "total": 0}},
    ]
    (tmp_path / "1.json").write_text(json.dumps(source))
    config = {"raw_dir": str(tmp_path), "team_aliases": {}, "player_aliases": {},
              "season_start": 2024, "season_end": 2024}
    tables = make_analytics(*build_tables(config), config)
    orange = tables["orange_cap"]
    assert len(orange) == 1
    # A: 4 runs off 1 ball (SR 400) beats B: 4 off 2 balls (SR 200)
    assert orange.iloc[0].player == "A" and orange.iloc[0].runs == 4
