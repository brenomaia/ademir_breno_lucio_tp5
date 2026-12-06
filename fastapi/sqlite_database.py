import os
import sqlite3

from sqlite_populate import populate

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


def create_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            hashed_password TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL REFERENCES users(id),
            text TEXT NOT NULL,
            intent TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    populate(cursor)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_db()
    print(f"Banco criado em {DB_PATH}")
