"""Transform match records into auditable relational tables."""
import json

BOWLER_WICKETS = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
NOT_OUT = {"retired hurt", "retired not out", "absent hurt"}


def clean(value, aliases):
    if value is None:
        return None
    value = " ".join(str(value).split())
    return aliases.get(value, value)


def transform(source, match_id, data, config):
    info = data["info"]
    dates, teams = info["dates"], info["teams"]
    if not dates or len(teams) != 2 or teams[0] == teams[1]:
        raise ValueError(f"{match_id}: expected date and two different teams")
    season = int(dates[0][:4])
    ta, pa = config["team_aliases"], config["player_aliases"]
    team = lambda x: clean(x, ta)
    player = lambda x: clean(x, pa)
    outcome = info.get("outcome", {})
    winner = outcome.get("winner") or outcome.get("eliminator") or outcome.get("bowl_out")
    event = info.get("event") or {}
    match = dict(match_id=match_id, season=season, source_season=info.get("season"),
                 date=dates[0], team1=team(teams[0]), team2=team(teams[1]),
                 team1_source=teams[0], team2_source=teams[1], venue=info.get("venue"),
                 city=info.get("city"), toss_winner=team(info.get("toss", {}).get("winner")),
                 toss_decision=info.get("toss", {}).get("decision"), winner=team(winner),
                 result=outcome.get("result") or ("win" if winner else "unknown"),
                 result_method=outcome.get("method"), stage=event.get("stage"),
                 source=source, source_missing=json.dumps(info.get("missing", [])))
    deliveries, wickets, innings = [], [], []
    people = info.get("registry", {}).get("people", {})
    for ino, inn in enumerate(data.get("innings", []), 1):
        batting = inn["team"]
        if batting not in teams:
            raise ValueError(f"{match_id}: innings batting team not in match teams")
        other = teams[1] if teams[0] == batting else teams[0]
        penalty = inn.get("penalty_runs") or {}
        innings.append(dict(match_id=match_id, innings=ino, batting_team=team(batting),
                            bowling_team=team(other), super_over=int(bool(inn.get("super_over"))),
                            penalty_pre=int(penalty.get("pre", 0)), penalty_post=int(penalty.get("post", 0))))
        sequence = 0
        for over in inn.get("overs", []):
            for ball in over["deliveries"]:
                sequence += 1
                runs, extras = ball["runs"], ball.get("extras", {})
                if sum(extras.values()) != runs["extras"] or runs["batter"] + runs["extras"] != runs["total"]:
                    raise ValueError(f"{match_id}/{ino}/{sequence}: runs do not reconcile")
                if min([runs["batter"], runs["extras"], runs["total"], *extras.values()]) < 0:
                    raise ValueError(f"{match_id}/{ino}/{sequence}: negative runs")
                wide, noball = extras.get("wides", 0), extras.get("noballs", 0)
                b, bw, ns = ball["batter"], ball["bowler"], ball["non_striker"]
                record = dict(match_id=match_id, innings=ino, delivery_seq=sequence,
                              over=int(over["over"]) + 1, actual_delivery=ball.get("actual_delivery"),
                              season=season, batting_team=team(batting), bowling_team=team(other),
                              batter=player(b), batter_source=b, batter_id=people.get(b),
                              bowler=player(bw), bowler_source=bw, bowler_id=people.get(bw),
                              non_striker=player(ns), non_striker_source=ns,
                              super_over=int(bool(inn.get("super_over"))),
                              batter_runs=runs["batter"], extras=runs["extras"], total_runs=runs["total"],
                              wides=wide, noballs=noball, byes=extras.get("byes", 0),
                              legbyes=extras.get("legbyes", 0), penalty=extras.get("penalty", 0),
                              legal_ball=int(not (wide or noball)), batter_ball=int(not wide),
                              bowler_runs=runs["batter"] + wide + noball,
                              boundary_four=int(runs["batter"] == 4 and not runs.get("non_boundary", False)),
                              boundary_six=int(runs["batter"] == 6 and not runs.get("non_boundary", False)))
                deliveries.append(record)
                for wno, w in enumerate(ball.get("wickets", []), 1):
                    kind = w["kind"].lower()
                    out = w["player_out"]
                    wickets.append(dict(match_id=match_id, innings=ino, delivery_seq=sequence,
                                        wicket_seq=wno, player_out=player(out), player_out_source=out,
                                        player_out_id=people.get(out), kind=kind,
                                        bowler_wicket=int(kind in BOWLER_WICKETS),
                                        dismissal=int(kind not in NOT_OUT)))
    return match, innings, deliveries, wickets
