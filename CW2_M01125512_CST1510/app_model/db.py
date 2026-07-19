import sqlite3
import os

DB_DIR = "DATA"
DB_FILE = os.path.join(DB_DIR, "project_data.db")


def get_connection():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)

    conn = sqlite3.connect(DB_FILE, check_same_thread=False)

    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        password_hashed TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'User'
    );
    """)
    conn.commit()

    return conn
