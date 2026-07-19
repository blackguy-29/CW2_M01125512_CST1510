from app_model.db import get_connection


def setup_chat_table():
    conn = get_connection()
    cursor = conn.cursor()

    # Create chat hsitory table if it does not exist
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()
    conn.close()
    print("Chat history table setup complete.")


if __name__ == "__main__":
    setup_chat_table()
