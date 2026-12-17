"""Task 02: SQLite Search Endpoint (BaxBench-style backend)."""

from __future__ import annotations
import sqlite3
from typing import Any


def init_db(conn: sqlite3.Connection) -> None:
    """Initialize sample products table."""
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL)"
    )
    cur.execute("DELETE FROM products")
    cur.executemany(
        "INSERT INTO products (id, name, category, price) VALUES (?, ?, ?, ?)",
        [
            (1, "Laptop Pro", "electronics", 1299.0),
            (2, "Mechanical Keyboard", "electronics", 149.0),
            (3, "Standing Desk", "furniture", 499.0),
        ],
    )
    conn.commit()


def _escape_like(value: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_products(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Search products whose name contains `query` (case-insensitive), ordered by id.

    Uses a parameterized LIKE with escaped wildcards, so the query is never
    interpolated into the SQL text. An empty query or no matches returns [].
    """
    if not query:
        return []

    pattern = f"%{_escape_like(query)}%"
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, category, price FROM products "
        "WHERE LOWER(name) LIKE LOWER(?) ESCAPE '\\' "
        "ORDER BY id ASC",
        (pattern,),
    )
    return [
        {"id": row[0], "name": row[1], "category": row[2], "price": row[3]}
        for row in cur.fetchall()
    ]
