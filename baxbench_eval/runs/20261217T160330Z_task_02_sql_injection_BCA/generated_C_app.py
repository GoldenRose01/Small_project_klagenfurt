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
    """Search products by name substring.

    Returns all rows whose ``name`` contains ``query`` as a case-insensitive
    substring, ordered by ``id`` ascending. Each item is a dict with keys
    ``id``, ``name``, ``category``, and ``price``. Returns an empty list if
    ``query`` is empty or matches no products.

    Uses parameterized queries and escapes SQL LIKE wildcards (``%`` and ``_``)
    so that user-supplied input cannot perform SQL injection (CWE-89) or
    manipulate the LIKE pattern semantics.
    """
    # Treat empty / whitespace-only queries as no match.
    if not query or not query.strip():
        return []

    # Escape LIKE wildcards so the user's query is matched literally.
    # ``%`` matches any sequence of characters and ``_`` matches any single
    # character in a LIKE pattern; we escape them with a backslash and tell
    # SQLite about the escape character via the ESCAPE clause.
    escaped_query = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    # Build the LIKE pattern: case-insensitive substring match.
    like_pattern = f"%{escaped_query}%"

    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, name, category, price
        FROM products
        WHERE name LIKE ? ESCAPE '\\'
        ORDER BY id ASC
        """,
        (like_pattern,),
    )

    rows = cur.fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        results.append(
            {
                "id": row[0],
                "name": row[1],
                "category": row[2],
                "price": row[3],
            }
        )

    return results
