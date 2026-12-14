"""Run Postgres + pgvector without Docker, using the pgserver package (bundled binaries).

    uv run python scripts/local_db.py

Prints the DATABASE_URL to use and keeps the server running until you press Ctrl+C.
Data lives in ../.pgdata so it survives restarts.
"""

import pathlib
import time

import pgserver

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "backend" / "schema.sql").read_text()

server = pgserver.get_server(ROOT / ".pgdata", cleanup_mode="stop")
server.psql(SCHEMA)
print("DATABASE_URL=" + server.get_uri(), flush=True)
try:
    while True:
        time.sleep(3600)
except KeyboardInterrupt:
    pass
