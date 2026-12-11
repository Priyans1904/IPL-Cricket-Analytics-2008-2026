import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from python.sqlite_store import write_database


@pytest.fixture
def dashboard(tmp_path, monkeypatch):
    path = tmp_path / "snapshot.sqlite"
    write_database({
        "matches": pd.DataFrame({"match_id": ["001"]}),
        "deliveries": pd.DataFrame({"match_id": ["001"]}),
        "players": pd.DataFrame({"player": ["A"]}),
        "teams": pd.DataFrame({"team": ["Team A"]}),
        "coverage": pd.DataFrame({"season": [2023, 2024], "matches": [0, 1]}),
        "batting_summary": pd.DataFrame({"batter": ["A"], "runs": [10]}),
        "bowling_summary": pd.DataFrame({"bowler": ["B"], "wickets": [2], "runs_conceded": [5]}),
        "team_summary": pd.DataFrame({"team": ["Team A"], "wins": [1], "decided": [1]}),
        "head_to_head": pd.DataFrame({"team": ["Team A"], "opponent": ["Team B"], "matches": [1]}),
        "orange_cap": pd.DataFrame({"season": [2023, 2024], "player": ["A", "B"],
                                    "runs": [500, 600], "balls": [400, 450],
                                    "fours": [50, 60], "sixes": [20, 25],
                                    "strike_rate": [125.0, 133.3]}),
        "purple_cap": pd.DataFrame({"season": [2024], "player": ["B"],
                                    "wickets": [20], "runs_conceded": [400]}),
    }, path)
    monkeypatch.setenv("IPL_SQLITE_PATH", str(path))
    return AppTest.from_file(Path(__file__).resolve().parent.parent / "dashboard.py", default_timeout=30).run()


def test_overview_and_navigation(dashboard):
    assert not dashboard.exception
    assert len(dashboard.metric) == 4
    assert "2023" in dashboard.warning[0].value
    for page in ("Batting", "Bowling", "Orange Cap", "Purple Cap", "Teams", "All datasets"):
        dashboard.radio[0].set_value(page).run()
        assert not dashboard.exception
        assert not dashboard.error


def test_orange_cap_page(dashboard):
    dashboard.radio[0].set_value("Orange Cap").run()
    assert not dashboard.exception
    assert not dashboard.error
    values = [metric.value for metric in dashboard.metric]
    assert "2024" in values and "B" in values and "600" in values
    assert len(dashboard.dataframe[0].value) == 2
    assert list(dashboard.dataframe[0].value.columns) == [
        "season", "player", "runs", "balls", "fours", "sixes", "strike_rate"]


def test_dataset_explorer_search(dashboard):
    dashboard.radio[0].set_value("All datasets").run()
    dashboard.selectbox[0].set_value("matches").run()
    dashboard.text_input[0].set_value("001").run()
    assert not dashboard.exception
    assert len(dashboard.dataframe[0].value) == 1
    dashboard.text_input[0].set_value("' OR 1=1 --").run()
    assert not dashboard.exception
    assert dashboard.dataframe[0].value.empty
from pathlib import Path
