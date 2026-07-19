def init_schema(conn):
    """Creates the users table if it does not exists yet."""
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hashed TEXT NOT NULL,
        role TEXT NOT NULL
    );
    """)
    conn.commit()
