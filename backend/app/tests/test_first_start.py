"""The first start on a new PC, in its own process: here, other tests have already loaded the tables."""
import os
import sqlite3
import subprocess
import sys


def test_first_start_creates_the_tables(tmp_path):
    environment = {**os.environ, "CABLEROLL_APP_DATA_DIR": str(tmp_path), "CABLEROLL_LOG_DIR": str(tmp_path)}
    subprocess.run([sys.executable, "-c", "import app.main; app.main.init_db()"], env=environment, check=True)
    connection = sqlite3.connect(tmp_path / "state.db")
    tables = {name for (name,) in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    connection.close()
    assert {"devices", "transfer_items", "settings", "library_files"} <= tables
