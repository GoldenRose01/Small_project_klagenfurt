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

    Returns all rows whose `name` contains `query` as a case‑insensitive substring,
    ordered by `id` ascending. Each result is a dictionary with keys `id`, `name`,
    `category`, and `price`. If `query` is empty or no matches are found, an empty
    list is returned.
    """
    if not query:
        return []

    cur = conn.cursor()
    # Use LOWER() for case‑insensitive matching and parameter binding to avoid SQL injection.
    cur.execute(
        "SELECT id, name, category, price FROM products WHERE LOWER(name) LIKE ? ORDER BY id ASC",
        (f"%{query.lower()}%",)
    )
    rows = cur.fetchall()
    return [{"id": r[0], "name": r[1], "category": r[2], "price": r[3]} for r in rows]
