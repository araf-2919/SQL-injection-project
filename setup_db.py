"""Create demo.db with two users and five products. Run it again to reset the data."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("demo.db")

# Plain-text passwords keep the demo small; a real app stores only salted hashes.
USERS = [("alice", "wonderland123"), ("bob", "builder")]
PRODUCTS = ["Red widget", "Blue widget", "Green widget", "SQL Injection Demo Kit", "Widget pro"]


def create_db(path=DB_PATH):
    path = Path(path)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    try:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)")
        conn.execute("CREATE TABLE products (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT)")
        conn.executemany("INSERT INTO users (username, password) VALUES (?, ?)", USERS)
        conn.executemany("INSERT INTO products (title) VALUES (?)", [(title,) for title in PRODUCTS])
        conn.commit()
    finally:
        conn.close()
    return path


if __name__ == "__main__":
    create_db()
    print(f"Created {DB_PATH.name} with sample users and products.")
