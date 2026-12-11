import pytest
import pandas as pd
from python.transform import transform
from python.pipeline import validate


def sample():
    return {"info": {"dates": ["2024-04-01"], "teams": ["Old", "B"]}, "innings": [
        {"team": "Old", "overs": [{"over": 0, "deliveries": [
            {"batter": "A", "non_striker": "N", "bowler": "X",
             "runs": {"batter": 0, "extras": 1, "total": 1}, "extras": {"wides": 1},
             "wickets": [{"kind": "stumped", "player_out": "A"}]},
            {"batter": "A", "non_striker": "N", "bowler": "X",
             "runs": {"batter": 4, "extras": 1, "total": 5}, "extras": {"noballs": 1},
             "wickets": [{"kind": "run out", "player_out": "N"}]},
            {"batter": "A", "non_striker": "N", "bowler": "X",
             "runs": {"batter": 0, "extras": 4, "total": 4}, "extras": {"byes": 4}},
        ]}]}]}


CONFIG = {"team_aliases": {"Old": "New"}, "player_aliases": {}}


def test_cricket_rules():
    match, innings, balls, wickets = transform("test", "1", sample(), CONFIG)
    assert match["team1"] == "New" and match["team1_source"] == "Old"
    assert [b["legal_ball"] for b in balls] == [0, 0, 1]
    assert [b["batter_ball"] for b in balls] == [0, 1, 1]
    assert [b["bowler_runs"] for b in balls] == [1, 5, 0]
    assert [w["bowler_wicket"] for w in wickets] == [1, 0]
    validate(pd.DataFrame([match]), pd.DataFrame(innings), pd.DataFrame(balls), pd.DataFrame(wickets))


def test_score_mismatch_fails():
    raw = sample()
    raw["innings"][0]["overs"][0]["deliveries"][0]["runs"]["total"] = 9
    with pytest.raises(ValueError, match="reconcile"):
        transform("test", "1", raw, CONFIG)
