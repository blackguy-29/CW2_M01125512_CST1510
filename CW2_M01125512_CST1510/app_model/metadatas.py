import pandas as pd
import os

CSV_PATH = os.path.join("DATA", "datasets_metadata.csv")
TABLE_NAME = "datasets_metadata"


def migrate_csv(conn):
    """Reads the raw datasets metadata CSV and saves it into the SQLite table."""
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH)
        df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)


def get_data(conn):
    """Queries the datasets metadata table from SQLite."""
    try:
        return pd.read_sql(f"SELECT * FROM {TABLE_NAME};", conn)
    except Exception:
        return pd.DataFrame()


def add_new_ticket(conn, ticket_id, priority, category, date_created):
    """Insert a new user-submitted IT ticket into the SQLite table."""
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO it_tickets (ticket_id, priority, category, date_created) 
            VALUES (?, ?, ?, ?);
            """,
            (ticket_id, priority, category, date_created)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving ticket: {e}")
        return False
