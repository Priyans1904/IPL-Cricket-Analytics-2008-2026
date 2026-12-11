import sqlite3
from contextlib import closing

import pandas as pd
import pytest

from python.sqlite_store import write_database


def test_writes_all_tables_and_replaces_snapshot(tmp_path):
    path = tmp_path / "nested" / "analytics.sqlite"
    write_database({"matches": pd.DataFrame({"match_id": ["001", "002"]}),
                    "empty": pd.DataFrame({"player": pd.Series(dtype=str)})}, path)
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT match_id FROM matches ORDER BY match_id").fetchall() == [
            ("001",), ("002",)]
        assert connection.execute("SELECT COUNT(*) FROM empty").fetchone() == (0,)
    write_database({"matches": pd.DataFrame({"match_id": ["003"]})}, path)
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT match_id FROM matches").fetchall() == [("003",)]
        assert connection.execute("SELECT name FROM sqlite_master WHERE name='empty'").fetchone() is None


def test_failed_write_preserves_existing_database(tmp_path):
    path = tmp_path / "analytics.sqlite"
    write_database({"matches": pd.DataFrame({"match_id": ["001"]})}, path)
    with pytest.raises(pd.errors.DatabaseError, match="Execution failed"):
        write_database({"bad": pd.DataFrame({"value": [object()]})}, path)
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT match_id FROM matches").fetchall() == [("001",)]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["analytics.sqlite"]
