"""SQLite connection and schema management."""

import os
import sqlite3
import threading
import time
from contextlib import contextmanager

from backend.config import Config


SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL NOT NULL CHECK (amount > 0),
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('income', 'expense')),
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    transaction_date TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_transactions_date
    ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_type
    ON transactions(transaction_type);
"""
_wal_lock = threading.Lock()
_wal_initialized_paths = set()


def _enable_wal(connection, path):
    """Set WAL once per process, retrying startup contention across workers."""
    normalized_path = os.path.abspath(path)
    if normalized_path in _wal_initialized_paths:
        return
    with _wal_lock:
        if normalized_path in _wal_initialized_paths:
            return
        deadline = time.monotonic() + 10
        while True:
            try:
                mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
                if mode.lower() != "wal":
                    raise RuntimeError("SQLite could not enable WAL journal mode.")
                _wal_initialized_paths.add(normalized_path)
                return
            except sqlite3.OperationalError as error:
                if not any(word in str(error).lower() for word in ("locked", "busy")):
                    raise
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.05)


def get_database_path():
    """Return configured database location, resolving relative paths at project root."""
    path = os.environ.get("DATABASE_PATH", Config.DATABASE_PATH)
    if not os.path.isabs(path):
        path = os.path.join(Config.PROJECT_ROOT, path)
    return path


def get_connection():
    """Open a WAL-enabled connection with a bounded wait for concurrent writers."""
    path = get_database_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    connection = sqlite3.connect(path, timeout=10.0)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        _enable_wal(connection, path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
    except Exception:
        connection.close()
        raise


@contextmanager
def database_connection():
    """Commit a successful unit of work and always close its connection."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create the database and required indexes when the application starts."""
    with database_connection() as connection:
        connection.executescript(SCHEMA)
