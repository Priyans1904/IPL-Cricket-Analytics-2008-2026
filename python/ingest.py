"""Read Cricsheet JSON and Original CSV without modifying source files."""
import csv
import io
import json
import zipfile
from pathlib import Path


def original_csv(text):
    """Convert Cricsheet Original CSV rows into the common JSON-like structure."""
    rows = list(csv.reader(io.StringIO(text)))
    info, balls, penalties = {}, [], {}
    registry = {}
    for row in rows:
        if not row:
            continue
        if row[0] == "info":
            key = row[1]
            if key == "registry" and len(row) >= 5 and row[2] == "people":
                registry[row[3]] = row[4]
            else:
                info.setdefault(key, []).append(row[2:])
        elif row[0] == "ball":
            if len(row) < 16:
                raise ValueError("Original CSV ball row has fewer than 16 fields")
            balls.append(row)
        elif row[0] == "penalty_runs":
            penalties.setdefault(int(row[1]), {})[row[2]] = int(row[3])
        elif row[0] != "version":
            raise ValueError(f"Unsupported Original CSV row type: {row[0]}")

    def first(key, default=None):
        return info.get(key, [[default]])[0][0]

    outcome = {k: first(k) for k in ("winner", "eliminator", "bowl_out", "method") if first(k)}
    if first("outcome"):
        outcome["result"] = first("outcome")
    event = {"name": first("event"), "stage": first("event_stage")}
    common = {
        "teams": [r[0] for r in info.get("team", [])],
        "dates": [r[0].replace("/", "-") for r in info.get("date", [])],
        "season": first("season"), "venue": first("venue"), "city": first("city"),
        "event": event, "outcome": outcome,
        "toss": {"winner": first("toss_winner"), "decision": first("toss_decision")},
        "registry": {"people": registry},
    }
    innings = {}
    for row in balls:
        number = int(row[1])
        inn = innings.setdefault(number, {"team": row[3], "overs": {},
                                         "super_over": str(number) in [r[0] for r in info.get("super_over", [])],
                                         "penalty_runs": penalties.get(number, {})})
        if inn["team"] != row[3]:
            raise ValueError(f"Inconsistent batting team in innings {number}")
        over = int(row[2].split(".")[0])
        extras = {k: int(row[i]) for i, k in enumerate(("wides", "noballs", "byes", "legbyes", "penalty"), 9) if row[i]}
        kinds = row[14].split(",") if row[14] else []
        players = row[15].split(",") if row[15] else []
        if len(kinds) != len(players):
            raise ValueError("CSV wicket kinds and players do not align")
        delivery = {
            "actual_delivery": row[2], "batter": row[4], "non_striker": row[5],
            "bowler": row[6], "runs": {"batter": int(row[7]), "extras": int(row[8]),
                                        "total": int(row[7]) + int(row[8]),
                                        "non_boundary": len(row) > 17 and row[17].lower() == "true"},
            "extras": extras,
            "wickets": [{"kind": k.strip(), "player_out": p.strip()} for k, p in zip(kinds, players)],
        }
        inn["overs"].setdefault(over, []).append(delivery)
    if set(penalties) - set(innings):
        raise ValueError("Penalty runs exist for an innings without delivery rows")
    result = []
    for number, inn in sorted(innings.items()):
        if number != len(result) + 1:
            raise ValueError("CSV innings numbers are not consecutive")
        inn["overs"] = [{"over": k, "deliveries": v} for k, v in inn["overs"].items()]
        result.append(inn)
    return {"info": common, "innings": result}


def iter_sources(raw_dir):
    """Yield source name, match id, content; reject duplicate IDs downstream."""
    for path in sorted(Path(raw_dir).rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                for member in sorted(archive.namelist()):
                    p = Path(member)
                    if p.name.endswith("_info.csv"):
                        raise ValueError(f"{path.name}:{member}: Ashwin CSV is unsupported; supply Original CSV")
                    if p.suffix.lower() in (".json", ".csv"):
                        yield f"{path.name}:{member}", p.stem, archive.read(member).decode("utf-8-sig"), p.suffix.lower()
        elif path.name.endswith("_info.csv"):
            raise ValueError(f"{path}: Ashwin CSV is unsupported; supply Original CSV")
        elif path.suffix.lower() in (".json", ".csv"):
            yield str(path), path.stem, path.read_text(encoding="utf-8-sig"), path.suffix.lower()


def read_matches(raw_dir):
    seen = set()
    for source, match_id, content, extension in iter_sources(raw_dir):
        if match_id in seen:
            raise ValueError(f"Duplicate match id {match_id}; remove duplicate input representation ({source})")
        seen.add(match_id)
        try:
            data = json.loads(content) if extension == ".json" else original_csv(content)
            if "info" not in data:
                raise ValueError("missing info object; only Cricsheet JSON or Original CSV supported")
            yield source, match_id, data
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise ValueError(f"Invalid source {source}: {exc}") from exc
