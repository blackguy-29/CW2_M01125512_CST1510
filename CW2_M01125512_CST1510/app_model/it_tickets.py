import pandas as pd
import os

CSV_PATH = os.path.join("DATA", "it_tickets.csv")
TABLE_NAME = "it_tickets"


def migrate_csv(conn):
    """Reads the raw IT tickets CSV and saves it into the SQLite table."""
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH)
        df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)


def get_data(conn):
    """Queries the IT tickets table from SQLite."""
    try:
        return pd.read_sql(f"SELECT * FROM {TABLE_NAME};", conn)
    except Exception:
        return pd.DataFrame()


def add_new_ticket(conn, ticket_id, priority, category, date_created):
    """Inserts a new user-submitted IT ticket by automatically mapping to the CSV column names."""
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(it_tickets);")
        columns = [row[1] for row in cursor.fetchall()]

        id_col = next((c for c in columns if "id" in c.lower()), None)
        priority_col = next(
            (c for c in columns if "priority" in c.lower() or "status" in c.lower()), None)
        cat_col = next((c for c in columns if "cat" in c.lower()
                       or "type" in c.lower() or "issue" in c.lower()), None)
        date_col = next((c for c in columns if "date" in c.lower(
        ) or "create" in c.lower() or "time" in c.lower()), None)

        id_col = id_col or columns[0]
        priority_col = priority_col or columns[1]
        cat_col = cat_col or columns[2]
        date_col = date_col or columns[3]
        query = f"""
            INSERT INTO it_tickets ({id_col}, {priority_col}, {cat_col}, {date_col}) 
            VALUES (?, ?, ?, ?);
        """
        cursor.execute(query, (ticket_id, priority, category, date_created))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving ticket to database: {e}")
        return False
