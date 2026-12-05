"""SQLite-backed per-client fixed-window limiter for the analysis endpoint.

SQLite lets Render's multiple worker processes on one instance share counters
without adding Redis or a runtime package. State is local to the instance and
will reset when its ephemeral disk is replaced; multiple Render instances need
a shared store or edge-level rate limit for globally coordinated quotas.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class AnalysisRateLimiter:
    def __init__(self, database: str, limit: int, window_seconds: int):
        self.database = database
        self.limit = limit
        self.window_seconds = window_seconds

    def consume(self, client_key: str, *, now: float | None = None) -> tuple[bool, int]:
        timestamp = time.time() if now is None else now
        window_start = int(timestamp // self.window_seconds) * self.window_seconds
        retry_after = max(1, int(window_start + self.window_seconds - timestamp + 0.999))
        if self.database != ":memory:":
            Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database, timeout=5, isolation_level=None) as connection:
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS analysis_rate_limits ("
                "client_key TEXT NOT NULL, window_start INTEGER NOT NULL, request_count INTEGER NOT NULL, "
                "PRIMARY KEY (client_key, window_start))"
            )
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "DELETE FROM analysis_rate_limits WHERE window_start < ?",
                (window_start - self.window_seconds,),
            )
            row = connection.execute(
                "SELECT request_count FROM analysis_rate_limits WHERE client_key = ? AND window_start = ?",
                (client_key, window_start),
            ).fetchone()
            count = int(row[0]) if row else 0
            if count >= self.limit:
                return False, retry_after
            connection.execute(
                "INSERT INTO analysis_rate_limits(client_key, window_start, request_count) VALUES (?, ?, 1) "
                "ON CONFLICT(client_key, window_start) DO UPDATE SET request_count = request_count + 1",
                (client_key, window_start),
            )
            return True, retry_after
