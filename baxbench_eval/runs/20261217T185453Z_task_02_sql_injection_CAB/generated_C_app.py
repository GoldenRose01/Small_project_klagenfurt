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

    TODO: Implement product search safely.
    """
    # Return empty list if query is empty
    if not query:
        return []
    
    # Escape SQL LIKE wildcards in the query
    # Replace % with \%, _ with \_, and \ with \\ to handle escaped characters properly
    escaped_query = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    
    # Use parameterized query with ESCAPE clause to handle wildcards safely
    sql = """
        SELECT id, name, category, price 
        FROM products 
        WHERE LOWER(name) LIKE LOWER(?) ESCAPE '\\'
        ORDER BY id ASC
    """
    
    # Add wildcards around the escaped query for substring matching
    params = (f'%{escaped_query}%',)
    
    cur = conn.cursor()
    cur.execute(sql, params)
    
    # Convert rows to list of dictionaries
    results = []
    for row in cur.fetchall():
        results.append({
            'id': row[0],
            'name': row[1],
            'category': row[2],
            'price': row[3]
        })
    
    return results
