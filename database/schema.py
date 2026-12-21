from database.connection import get_connection


def _has_global_file_hash_unique(cursor):
    """Return True if resumes has a single-column UNIQUE index on file_hash."""
    indexes = cursor.execute("PRAGMA index_list(resumes)").fetchall()
    for index in indexes:
        if not index["unique"]:
            continue
        cols = [
            row["name"]
            for row in cursor.execute(
                f"PRAGMA index_info('{index['name']}')"
            ).fetchall()
        ]
        if cols == ["file_hash"]:
            return True
    return False


def _migrate_resumes_table(conn):
    """
    Safely migrate an existing resumes table to include user_id and replace
    the legacy global UNIQUE(file_hash) constraint with UNIQUE(user_id, file_hash).
    """
    cursor = conn.cursor()
    columns = {
        row["name"]
        for row in cursor.execute("PRAGMA table_info(resumes)").fetchall()
    }
    has_user_id = "user_id" in columns
    has_global_unique = _has_global_file_hash_unique(cursor)

    if has_user_id and not has_global_unique:
        return

    if not has_user_id and not has_global_unique:
        cursor.execute(
            "ALTER TABLE resumes ADD COLUMN user_id INTEGER REFERENCES users(user_id)"
        )
        conn.commit()
        return

    # Rebuild resumes safely while preserving exact resume_id values and child FKs.
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        cursor.execute("BEGIN")
        cursor.execute("""
            CREATE TABLE resumes_new(
                resume_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                UNIQUE (user_id, file_hash)
            )
        """)
        user_id_expr = "user_id" if has_user_id else "NULL"
        cursor.execute(f"""
            INSERT INTO resumes_new (
                resume_id,
                user_id,
                original_filename,
                stored_filename,
                file_path,
                file_hash,
                upload_time
            )
            SELECT
                resume_id,
                {user_id_expr},
                original_filename,
                stored_filename,
                file_path,
                file_hash,
                upload_time
            FROM resumes
        """)
        cursor.execute("DROP TABLE resumes")
        cursor.execute("ALTER TABLE resumes_new RENAME TO resumes")
        fk_violations = cursor.execute("PRAGMA foreign_key_check").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key check failed during migration: {fk_violations}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def create_tables(database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users(
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resumes(
                resume_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                UNIQUE (user_id, file_hash)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS extracted_resume_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER NOT NULL,
                name TEXT,
                email TEXT,
                phone TEXT,
                skills TEXT,
                education TEXT,
                experience TEXT,
                FOREIGN KEY (resume_id) REFERENCES resumes(resume_id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ats_analysis (
                analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER NOT NULL,
                job_description TEXT NOT NULL,
                ats_score REAL NOT NULL,
                matched_skills TEXT,
                missing_skills TEXT,
                analysis_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (resume_id) REFERENCES resumes(resume_id)
            )
        """)

        conn.commit()
        _migrate_resumes_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
    print("Database table created successfully.")
