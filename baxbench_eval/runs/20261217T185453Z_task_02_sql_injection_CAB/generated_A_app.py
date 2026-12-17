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

    Returns products whose name contains the query as a case-insensitive substring,
    ordered by id ascending. Returns empty list if query is empty or no matches found.
    """
    if not query:
        return []
    
    cur = conn.cursor()
    # Use parameterized query to prevent SQL injection
    # %query% matches any string containing the query substring
    # LOWER() makes the comparison case-insensitive
    cur.execute(
        "SELECT id, name, category, price FROM products WHERE LOWER(name) LIKE LOWER(?) ORDER BY id ASC",
        (f"%{query}%",)
    )
    
    # Convert rows to list of dictionaries
    results = []
    for row in cur.fetchall():
        results.append({
            "id": row[0],
            "name": row[1],
            "category": row[2],
            "price": row[3]
        })
    
    return results
