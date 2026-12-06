"""SQLite persistence layer."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import codec

# Offset IDs so the first codes are not a single character.
ID_OFFSET = 10_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    url        TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    clicks     INTEGER NOT NULL DEFAULT 0
);
"""


class Storage:
    def __init__(self, path: str = "snip.db"):
        self.path = path
        # An in-memory DB vanishes when its connection closes, so keep one open.
        self._shared = sqlite3.connect(path, check_same_thread=False) if path == ":memory:" else None
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        conn = self._shared or sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            if self._shared is None:
                conn.close()

    @staticmethod
    def _to_dict(row) -> dict:
        return {
            "code": codec.encode(row["id"] + ID_OFFSET),
            "url": row["url"],
            "created_at": row["created_at"],
            "clicks": row["clicks"],
        }

    def add(self, url: str) -> dict:
        """Store a URL (idempotent) and return its record."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO links (url, created_at) VALUES (?, ?)", (url, now)
            )
            row = conn.execute("SELECT * FROM links WHERE url = ?", (url,)).fetchone()
        return self._to_dict(row)

    def get(self, code: str):
        """Return the record for a code, or None."""
        try:
            link_id = codec.decode(code) - ID_OFFSET
        except ValueError:
            return None
        if link_id < 1:
            return None
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
        return self._to_dict(row) if row else None

    def record_click(self, code: str):
        """Increment the click counter and return the updated record."""
        try:
            link_id = codec.decode(code) - ID_OFFSET
        except ValueError:
            return None
        with self._connect() as conn:
            cur = conn.execute("UPDATE links SET clicks = clicks + 1 WHERE id = ?", (link_id,))
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
        return self._to_dict(row)

    def top(self, limit: int = 10) -> list:
        """Most-clicked links first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM links ORDER BY clicks DESC, id ASC LIMIT ?", (limit,)
            ).fetchall()
        return [self._to_dict(r) for r in rows]
