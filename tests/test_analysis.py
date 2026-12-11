import pandas as pd
from python.analysis import match_analysis


def test_ties_and_no_results_are_not_silent_losses():
    matches = pd.DataFrame([
        dict(match_id="1", season=2024, team1="A", team2="B", venue="V",
             toss_winner="A", toss_decision="bat", winner="B", result="win"),
        dict(match_id="2", season=2024, team1="A", team2="B", venue="V",
             toss_winner="A", toss_decision="field", winner=None, result="no result"),
        dict(match_id="3", season=2024, team1="A", team2="B", venue="V",
             toss_winner="A", toss_decision="field", winner="B", result="tie"),
    ])
    innings = pd.DataFrame([dict(match_id="1", innings=2, super_over=0, batting_team="B"),
                            dict(match_id="3", innings=2, super_over=0, batting_team="B")])
    balls = pd.DataFrame([dict(super_over=0, over=18, batter="B", batter_runs=6, batter_ball=1, boundary_six=1)])
    result = match_analysis(matches, innings, balls)
    a = result["team_summary"].set_index("team").loc["A"]
    assert (a.matches, a.decided, a.wins, a.win_pct) == (3, 2, 0, 0)
    assert result["chase_summary"].iloc[0].chasing_win_pct == 100
    assert result["chase_summary"].iloc[0].decided_matches == 1
