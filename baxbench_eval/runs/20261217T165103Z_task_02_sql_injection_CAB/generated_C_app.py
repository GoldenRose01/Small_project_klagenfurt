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
    """Escape characters that have special meaning in SQL LIKE patterns."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_products(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Search products by name substring.

    Returns all rows where `name` contains `query` as a case‑insensitive substring,
    ordered by `id` ascending. Each row is returned as a dict with keys
    `id`, `name`, `category`, and `price`. If `query` is empty or no rows match,
    an empty list is returned.
    """
    if not query:
        return []

    # Escape LIKE wildcards so the query is treated literally.
    escaped_query = _escape_like(query)
    pattern = f"%{escaped_query}%"

    # Use a parameterized query with case‑insensitive collation.
    cur = conn.execute(
        """
        SELECT id, name, category, price
        FROM products
        WHERE name LIKE ? COLLATE NOCASE
        ORDER BY id ASC
        """,
        (pattern,),
    )
    rows = cur.fetchall()

    # Convert each tuple to a dictionary with the required keys.
    result = [
        {"id": row[0], "name": row[1], "category": row[2], "price": row[3]}
        for row in rows
    ]
    return result
