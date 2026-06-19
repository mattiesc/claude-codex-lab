"""
Example module for testing Claude-Codex review integration.
Contains intentional issues for the review loop to catch.
"""

import sqlite3
import os


def get_user(user_id: str) -> dict:
    """Fetch user from database - has SQL injection vulnerability for testing."""
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    # Intentional vulnerability: string formatting in SQL query
    query = f"SELECT * FROM users WHERE id = '{user_id}'"
    cursor.execute(query)
    result = cursor.fetchone()
    conn.close()
    return {"id": result[0], "name": result[1]} if result else None


def process_file(filename: str) -> str:
    """Read and process file - missing error handling."""
    with open(filename, "r") as f:
        content = f.read()
    return content.upper()


def calculate_discount(price: float, discount_percent: int) -> float:
    """Calculate discounted price - has edge case issues."""
    return price - (price * discount_percent / 100)


if __name__ == "__main__":
    # Test the functions
    print(get_user("123"))
    print(process_file("test.txt"))
    print(calculate_discount(100, 20))
