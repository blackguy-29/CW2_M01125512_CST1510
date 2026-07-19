from app_model.hashing import generate_hash


def add_user(conn, username, email, password_raw, role="User"):
    """Hashe the password and add a new user to the database."""
    try:
        hashed_pwd = generate_hash(password_raw)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hashed, role) VALUES (?, ?, ?, ?);",
            (username, email, hashed_pwd, role)
        )
        conn.commit()
        return True
    except Exception:
        return False


def get_user_by_name(conn, username):
    """Gets a user's detail byt their username for login checks."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT username, password_hashed, role FROM users WHERE username = ?;", (username,))
    return cursor.fetchone()
# Add these to the bottom of app_model/users.py


def get_all_users(conn):
    """Returns a list of all usernames and their roles"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT username, role FROM users")
        return cursor.fetchall()
    except Exception as e:
        print(f"Error fetching users: {e}")
        return []


def delete_user_by_name(conn, username):
    """Delete a user profile from the database"""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE username = ?", (username,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error deleting user: {e}")
        return False


def update_user_role(conn, username, new_role):
    """Update a user's role in the system"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET role = ? WHERE username = ?", (new_role, username))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error updating role: {e}")
        return False
