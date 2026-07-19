import bcrypt


def generate_hash(password: str):
    """Hashes a plain passwrd using bcrypt with a new salt"""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password_bytes, salt)
    return hashed_bytes.decode('utf-8')


def is_valid_hash(password: str, stored_hash: str):
    """Check if the entered password mathces the saved hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8'))
    except Exception:
        return False
