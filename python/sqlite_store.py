"""Write a complete SQLite snapshot of the generated analytics tables."""
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def write_database(tables, path):
    """Replace the database only after every table has been written successfully."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".ipl_analytics_", suffix=".sqlite", dir=path.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(temporary)) as connection:
            with connection:
                for name, frame in tables.items():
                    frame.to_sql(name, connection, if_exists="fail", index=False)
                connection.execute("CREATE TABLE _snapshot_metadata (generated_at_utc TEXT NOT NULL)")
                connection.execute("INSERT INTO _snapshot_metadata VALUES (?)",
                                   (datetime.now(timezone.utc).isoformat(timespec="seconds"),))
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
