"""Descriptive match, venue, phase and player analyses."""
import pandas as pd


def match_analysis(matches, innings, deliveries):
    match_teams = pd.concat([
        matches.assign(team=matches.team1, opponent=matches.team2),
        matches.assign(team=matches.team2, opponent=matches.team1),
    ], ignore_index=True)
    match_teams["decided"] = match_teams.winner.notna().astype(int)
    match_teams["won"] = (match_teams.team == match_teams.winner).astype(int)
    team = match_teams.groupby("team", as_index=False).agg(
        matches=("match_id", "size"), decided=("decided", "sum"), wins=("won", "sum"))
    team["win_pct"] = 100 * team.wins.div(team.decided.replace(0, float("nan")))
    h2h = match_teams.groupby(["team", "opponent"], as_index=False).agg(
        matches=("match_id", "size"), decided=("decided", "sum"), wins=("won", "sum"))
    h2h["win_pct"] = 100 * h2h.wins.div(h2h.decided.replace(0, float("nan")))
    venue = match_teams.groupby(["venue", "team"], as_index=False).agg(
        matches=("match_id", "size"), decided=("decided", "sum"), wins=("won", "sum"))
    venue["win_pct"] = 100 * venue.wins.div(venue.decided.replace(0, float("nan")))
    toss = matches[matches.toss_winner.notna() & matches.winner.notna()].copy()
    toss["toss_winner_won"] = (toss.toss_winner == toss.winner).astype(int)
    toss_summary = toss.groupby("toss_decision", as_index=False).agg(
        decided_matches=("match_id", "size"), toss_winner_wins=("toss_winner_won", "sum"))
    toss_summary["win_pct"] = 100 * toss_summary.toss_winner_wins / toss_summary.decided_matches
    second = innings[(innings.innings == 2) & (innings.super_over == 0)][["match_id", "batting_team"]]
    chase = matches.merge(second, on="match_id", how="inner", validate="one_to_one")
    # A super-over/bowl-out winner did not win the regulation chase.
    chase = chase[chase.winner.notna() & (chase.result == "win")].copy()
    chase["chase_won"] = (chase.batting_team == chase.winner).astype(int)
    chase_summary = chase.groupby("season", as_index=False).agg(
        decided_matches=("match_id", "size"), chasing_wins=("chase_won", "sum"))
    chase_summary["chasing_win_pct"] = 100 * chase_summary.chasing_wins / chase_summary.decided_matches
    reg = deliveries[(deliveries.super_over == 0) & (deliveries.over.between(16, 20))]
    pressure = reg.groupby("batter", as_index=False).agg(
        death_runs=("batter_runs", "sum"), death_balls=("batter_ball", "sum"),
        death_sixes=("boundary_six", "sum"))
    pressure["death_strike_rate"] = 100 * pressure.death_runs.div(pressure.death_balls.replace(0, float("nan")))
    return {"team_summary": team, "head_to_head": h2h, "venue_team_summary": venue,
            "toss_summary": toss_summary, "chase_summary": chase_summary,
            "death_batting": pressure}
