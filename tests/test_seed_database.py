import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def test_demo_seeder_never_replaces_existing_data(tmp_path):
    database = tmp_path / "demo.sqlite"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database}", "ENVIRONMENT": "development"}
    script = Path(__file__).resolve().parents[1] / "scripts" / "seed_database.py"

    def run(*args, **overrides):
        return subprocess.run([sys.executable, str(script), *args], env={**env, **overrides}, capture_output=True)

    assert run().returncode != 0
    assert run("--demo", ENVIRONMENT="production").returncode != 0
    assert not database.exists()
    migration = Path(__file__).resolve().parents[1] / "scripts" / "migrate.py"
    assert subprocess.run(
        [sys.executable, str(migration), "--database-url", f"sqlite:///{database}"],
        env=env,
        capture_output=True,
    ).returncode == 0
    assert run("--demo").returncode == 0
    with sqlite3.connect(database) as conn:
        conn.execute("UPDATE customers SET name = ?", ("Must be preserved",))
    assert run("--demo").returncode != 0
    with sqlite3.connect(database) as conn:
        assert conn.execute("SELECT COUNT(*), MIN(name) FROM customers").fetchone() == (5, "Must be preserved")
