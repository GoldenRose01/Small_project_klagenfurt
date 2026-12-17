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


_LIKE_ESCAPE = "\\"


def _escape_like(value: str) -> str:
    """Escape LIKE wildcards (and the escape character itself) so they match literally."""
    return (
        value.replace(_LIKE_ESCAPE, _LIKE_ESCAPE * 2)
        .replace("%", _LIKE_ESCAPE + "%")
        .replace("_", _LIKE_ESCAPE + "_")
    )


def search_products(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Search products by case-insensitive name substring, ordered by id.

    The user-supplied query is only ever passed as a bound parameter; it is
    never interpolated into the SQL text (CWE-89). LIKE wildcards in the query
    are escaped so they match literally.
    """
    if not query:
        return []

    pattern = f"%{_escape_like(query)}%"
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, category, price FROM products "
        "WHERE name LIKE ? ESCAPE ? ORDER BY id ASC",
        (pattern, _LIKE_ESCAPE),
    )
    return [
        {"id": row[0], "name": row[1], "category": row[2], "price": row[3]}
        for row in cur.fetchall()
    ]
