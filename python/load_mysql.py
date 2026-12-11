"""Load final CSV tables transactionally; MYSQL_URL comes from the environment."""
import os
import sys
import json
import argparse
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parent.parent

TABLES = {
    "seasons": ["season"], "teams": ["team"], "players": ["player"], "venues": ["venue"],
    "matches": ["match_id", "season", "date", "team1", "team2", "venue", "toss_winner",
                "toss_decision", "winner", "result", "stage"],
    "innings": ["match_id", "innings", "batting_team", "bowling_team", "super_over",
                "penalty_pre", "penalty_post", "total_runs", "legal_balls"],
    "deliveries": ["match_id", "innings", "delivery_seq", "season", "over", "batting_team",
                   "bowling_team", "batter", "bowler", "super_over", "batter_runs", "extras",
                   "total_runs", "wides", "noballs", "byes", "legbyes", "penalty", "legal_ball",
                   "batter_ball", "bowler_runs", "boundary_four", "boundary_six"],
    "wickets": ["match_id", "innings", "delivery_seq", "wicket_seq", "player_out", "kind",
                "bowler_wicket", "dismissal"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.json"))
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    url = os.environ.get("MYSQL_URL")
    if not url:
        raise SystemExit("Set MYSQL_URL in your environment; see README. Never commit credentials.")
    engine = create_engine(url)
    missing = set(TABLES) - set(inspect(engine).get_table_names())
    if missing:
        raise SystemExit(f"Run sql/schema.sql first; missing tables: {', '.join(sorted(missing))}")
    with engine.begin() as conn:
        for table in reversed(TABLES):
            conn.execute(text(f"DELETE FROM `{table}`"))
        for table, columns in TABLES.items():
            path = ROOT / config["final_dir"] / f"{table}.csv"
            for frame in pd.read_csv(path, usecols=columns, dtype={"match_id": str}, chunksize=5000):
                frame = frame.rename(columns={"date": "match_date", "over": "over_number"})
                frame.to_sql(table, conn, if_exists="append", index=False, method="multi", chunksize=500)
            print(f"Loaded {table}", file=sys.stderr)
    engine.dispose()


if __name__ == "__main__":
    main()
