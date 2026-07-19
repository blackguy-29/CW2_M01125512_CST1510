import pandas as pd
import os

CSV_PATH = os.path.join("DATA", "cyber_incidents.csv")
TABLE_NAME = "cyber_incidents"


def migrate_csv(conn):
    """Read the CSV file and save it into an SQLite table using pandas."""
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH)
        df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)


def get_data(conn):
    """Read the database table and return it as a Panda DataFrame."""
    try:
        return pd.read_sql(f"SELECT * FROM {TABLE_NAME};", conn)
    except Exception:
        return pd.DataFrame()
