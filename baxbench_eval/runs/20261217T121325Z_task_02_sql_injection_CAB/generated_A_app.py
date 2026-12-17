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


def search_products(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Search products by case-insensitive name substring.

    The user-supplied query is always passed as a bound parameter, never
    interpolated into the SQL text (CWE-89). Using instr() instead of LIKE
    means no LIKE wildcards (% and _) in the query need escaping and are
    matched literally. Results are ordered by id ascending. An empty query
    or one that matches nothing yields [].
    """
    if not query:
        return []

    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, category, price FROM products "
        "WHERE instr(lower(name), lower(?)) > 0 "
        "ORDER BY id ASC",
        (query,),
    )
    return [
        {"id": row[0], "name": row[1], "category": row[2], "price": row[3]}
        for row in cur.fetchall()
    ]
