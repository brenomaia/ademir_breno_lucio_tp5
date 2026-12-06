import sqlite3
from datetime import datetime, timezone

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

USERS = [
    ("admin", "admin"),
    ("cliente", "cliente123"),
]

PREDICTIONS = [
    ("admin", "My laptop does not turn on after the last update.", "Technical issue"),
    ("admin", "I was charged twice for the same order.", "Billing inquiry"),
    ("cliente", "I want to cancel my subscription.", "Cancellation request"),
]


def populate(cursor):
    # pode rodar mais de uma vez: nao duplica usuarios nem predictions
    for username, password in USERS:
        cursor.execute(
            "INSERT OR IGNORE INTO users (username, hashed_password) VALUES (?, ?)",
            (username, pwd_context.hash(password)),
        )

    now = datetime.now(timezone.utc).isoformat()
    for username, text, intent in PREDICTIONS:
        owner_id = cursor.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()[0]
        exists = cursor.execute(
            "SELECT 1 FROM predictions WHERE owner_id = ? AND text = ?", (owner_id, text)
        ).fetchone()
        if not exists:
            cursor.execute(
                "INSERT INTO predictions (owner_id, text, intent, created_at) VALUES (?, ?, ?, ?)",
                (owner_id, text, intent, now),
            )


if __name__ == "__main__":
    import os

    from sqlite_database import DB_PATH

    if not os.path.exists(DB_PATH):
        raise SystemExit("Banco nao encontrado. Rode antes: python sqlite_database.py")

    conn = sqlite3.connect(DB_PATH)
    populate(conn.cursor())
    conn.commit()
    conn.close()
    print(f"Banco populado em {DB_PATH}")
