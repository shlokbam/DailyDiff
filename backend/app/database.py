import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional
from app.config import DB_PATH, HISTORY_FILE_PATH, DATABASE_URL

def get_db_connection():
    """Retrieve database connection, dynamically choosing between PostgreSQL and SQLite."""
    if DATABASE_URL:
        import psycopg2
        return psycopg2.connect(DATABASE_URL)
    else:
        return sqlite3.connect(DB_PATH)

def init_db():
    """Initialize the database (subscribers table)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    if DATABASE_URL:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscribers (
                id SERIAL PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
    else:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscribers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
    conn.commit()
    conn.close()

def add_subscriber(email: str) -> bool:
    """Add a new subscriber. Returns False if already on the list. Database errors are raised, not hidden."""
    email_clean = email.strip().lower()
    placeholder = "%s" if DATABASE_URL else "?"
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"INSERT INTO subscribers (email) VALUES ({placeholder}) ON CONFLICT (email) DO NOTHING", (email_clean,))
        rows_affected = cursor.rowcount
        conn.commit()
        return rows_affected > 0
    finally:
        conn.close()

def remove_subscriber(email: str) -> bool:
    """Remove a subscriber. Returns True if found and removed. Database errors are raised, not hidden."""
    email_clean = email.strip().lower()
    placeholder = "%s" if DATABASE_URL else "?"
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM subscribers WHERE email = {placeholder}", (email_clean,))
        rows_affected = cursor.rowcount
        conn.commit()
        return rows_affected > 0
    finally:
        conn.close()

def is_subscribed(email: str) -> bool:
    """Check whether an address is on the list. Database errors are raised."""
    email_clean = email.strip().lower()
    placeholder = "%s" if DATABASE_URL else "?"
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"SELECT 1 FROM subscribers WHERE email = {placeholder}", (email_clean,))
        return cursor.fetchone() is not None
    finally:
        conn.close()

def get_subscribers() -> List[str]:
    """Retrieve all active subscriber email addresses."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT email FROM subscribers")
    emails = [row[0] for row in cursor.fetchall()]
    conn.close()
    return emails

def init_history_file():
    """Ensure history.json exists and is initialized as an empty list."""
    if not HISTORY_FILE_PATH.exists():
        HISTORY_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(HISTORY_FILE_PATH, "w") as f:
            json.dump([], f, indent=2)

def read_history() -> List[Dict[str, Any]]:
    """Read all historical briefs."""
    init_history_file()
    try:
        with open(HISTORY_FILE_PATH, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_history(history_data: List[Dict[str, Any]]):
    """Overwrite the history file with updated records."""
    HISTORY_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(HISTORY_FILE_PATH, "w") as f:
        json.dump(history_data, f, indent=2)

def append_to_history(briefs: List[Dict[str, Any]], date_str: str) -> Dict[str, Any]:
    """Append a new list of daily briefs to the history index."""
    history = read_history()
    existing_index = next((i for i, item in enumerate(history) if item.get("date") == date_str), None)
    new_entry = {
        "date": date_str,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "briefs": briefs
    }
    if existing_index is not None:
        history[existing_index] = new_entry
    else:
        history.append(new_entry)
    save_history(history)
    return new_entry
