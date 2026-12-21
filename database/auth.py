import hashlib
import hmac
import os
import re
import sqlite3

from database.connection import get_connection


PASSWORD_ITERATIONS = 260_000
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def hash_password(password):
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password, stored_hash):
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_hex = parts[3]
    except ValueError:
        return False

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(derived.hex(), expected_hex)


def normalize_email(email):
    """Strip and lowercase an email address."""
    return (email or "").strip().lower()


def is_valid_email(email):
    """Return True if email has a valid standard format."""
    return bool(EMAIL_PATTERN.match(normalize_email(email)))


def create_user(name, email, password, database_name=None):
    """
    Create a new user account with a salted password hash.
    Returns (True, user_dict) on success or (False, error_message) on failure.
    """
    clean_name = (name or "").strip()
    clean_email = normalize_email(email)

    if not clean_name:
        return False, "Full name is required."
    if not is_valid_email(clean_email):
        return False, "Please enter a valid email address."
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."

    password_hash = hash_password(password)
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
            """,
            (clean_name, clean_email, password_hash),
        )
        conn.commit()
        user_id = cursor.lastrowid
        return True, {
            "user_id": user_id,
            "name": clean_name,
            "email": clean_email,
        }
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    finally:
        conn.close()


def authenticate_user(email, password, database_name=None):
    """
    Authenticate an existing user by email and password.
    Returns (True, user_dict) on success or (False, error_message) on failure.
    """
    clean_email = normalize_email(email)
    if not clean_email or not password:
        return False, "Please enter both email and password."

    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        row = cursor.execute(
            """
            SELECT user_id, name, email, password
            FROM users
            WHERE email = ?
            """,
            (clean_email,),
        ).fetchone()
    finally:
        conn.close()

    if not row or not verify_password(password, row["password"]):
        return False, "Invalid email or password."

    return True, {
        "user_id": row["user_id"],
        "name": row["name"],
        "email": row["email"],
    }


def get_user_by_id(user_id, database_name=None):
    """Fetch public user profile fields by user_id."""
    if user_id is None:
        return None
    conn = get_connection(database_name)
    try:
        row = conn.execute(
            "SELECT user_id, name, email, created_at FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def count_unassigned_resumes(database_name=None):
    """Count legacy/guest resumes that have no owning user_id yet."""
    conn = get_connection(database_name)
    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM resumes WHERE user_id IS NULL"
        ).fetchone()[0]
    finally:
        conn.close()
    return int(count)


def claim_unassigned_resumes(user_id, database_name=None):
    """Assign existing guest/unowned resumes (user_id IS NULL) to user_id."""
    if user_id is None:
        return 0
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE resumes SET user_id = ? WHERE user_id IS NULL",
            (user_id,),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()
