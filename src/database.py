import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "search_state.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS checked_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source TEXT NOT NULL,
        external_id TEXT NOT NULL,
        url TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_match INTEGER DEFAULT 0,
        confidence TEXT,
        reason TEXT,
        UNIQUE(source, external_id)
    );
    """)
    conn.commit()
    return conn

def is_checked(source: str, ext_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM checked_items WHERE source = ? AND external_id = ?", (source, str(ext_id)))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def mark_checked(source: str, ext_id: str, url: str, is_match: bool, confidence: str, reason: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR IGNORE INTO checked_items (source, external_id, url, is_match, confidence, reason)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (source, str(ext_id), url, 1 if is_match else 0, confidence, reason))
    conn.commit()
    conn.close()
