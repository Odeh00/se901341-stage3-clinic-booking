"""Tier-3 (Data) access helpers.

Only the Business Logic tier (src/services) imports this module; the web
tier never talks to the database directly (Stage 2 three-tier rule).
Every query in the project uses parameter placeholders (?) — prepared
statements — never string formatting (NFR-3).
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


class Database:
    def __init__(self, path):
        self.path = str(path)

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_schema(self):
        with self.connect() as conn:
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # ----- simple read helpers -------------------------------------------
    def query_all(self, sql, params=()):
        conn = self.connect()
        try:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def query_one(self, sql, params=()):
        conn = self.connect()
        try:
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    # ----- write helpers -------------------------------------------------
    @contextmanager
    def transaction(self):
        """BEGIN IMMEDIATE … COMMIT / ROLLBACK.

        IMMEDIATE takes the write lock at the start, so two concurrent
        bookings of the same slot are serialised (NFR-4)."""
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def execute(self, sql, params=()):
        with self.transaction() as conn:
            cur = conn.execute(sql, params)
            return cur.lastrowid, cur.rowcount
