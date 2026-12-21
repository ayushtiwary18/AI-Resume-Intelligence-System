import sqlite3

from database.auth import (
    authenticate_user,
    claim_unassigned_resumes,
    count_unassigned_resumes,
    create_user,
    get_user_by_id,
    hash_password,
    verify_password,
)
from database.operations import (
    delete_resume,
    get_all_resumes,
    get_resume_by_hash,
    save_ats_analysis,
    save_extracted_data,
    save_resume,
)
from database.schema import create_tables


def test_hash_and_verify_password():
    hashed_a = hash_password("Secret123!")
    hashed_b = hash_password("Secret123!")

    assert hashed_a != hashed_b  # random salt per hash
    assert hashed_a.startswith("pbkdf2_sha256$")
    assert verify_password("Secret123!", hashed_a) is True
    assert verify_password("WrongPass!", hashed_a) is False
    assert verify_password("Secret123!", "plaintext") is False
    assert verify_password("", hashed_a) is False


def test_create_and_authenticate_user(tmp_path):
    db_path = str(tmp_path / "auth_test.db")
    create_tables(db_path)

    ok, user = create_user("Ayush Tiwary", "Ayush@Example.com", "strongpass", database_name=db_path)
    assert ok is True
    assert user["email"] == "ayush@example.com"
    assert "password" not in user

    # Verify password is stored hashed, not plaintext
    conn = sqlite3.connect(db_path)
    stored_pw = conn.execute(
        "SELECT password FROM users WHERE user_id = ?",
        (user["user_id"],),
    ).fetchone()[0]
    conn.close()
    assert stored_pw != "strongpass"
    assert stored_pw.startswith("pbkdf2_sha256$")

    # Duplicate email rejected (case-insensitive)
    dup_ok, dup_msg = create_user("Other", "ayush@example.com", "anotherpass", database_name=db_path)
    assert dup_ok is False
    assert "already exists" in dup_msg.lower()

    # Authenticate valid & invalid
    auth_ok, auth_user = authenticate_user("AYUSH@example.com", "strongpass", database_name=db_path)
    assert auth_ok is True
    assert auth_user["user_id"] == user["user_id"]

    bad_ok, bad_msg = authenticate_user("ayush@example.com", "wrongpass", database_name=db_path)
    assert bad_ok is False
    assert "invalid" in bad_msg.lower()

    fetched = get_user_by_id(user["user_id"], database_name=db_path)
    assert fetched["name"] == "Ayush Tiwary"


def test_create_user_validation_errors(tmp_path):
    db_path = str(tmp_path / "auth_val.db")
    create_tables(db_path)

    assert create_user("", "a@b.com", "password123", database_name=db_path)[0] is False
    assert create_user("A", "not-an-email", "password123", database_name=db_path)[0] is False
    assert create_user("A", "a@b.com", "12345", database_name=db_path)[0] is False


def test_legacy_db_migration_preserves_data_and_isolates_users(tmp_path):
    db_path = str(tmp_path / "legacy.db")

    # Recreate pre-auth schema (global UNIQUE on file_hash, no user_id column)
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE users(
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE resumes(
            resume_id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_hash TEXT UNIQUE NOT NULL,
            upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE extracted_resume_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER NOT NULL,
            name TEXT,
            email TEXT,
            phone TEXT,
            skills TEXT,
            education TEXT,
            experience TEXT,
            FOREIGN KEY (resume_id) REFERENCES resumes(resume_id)
        );
        CREATE TABLE ats_analysis (
            analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER NOT NULL,
            job_description TEXT NOT NULL,
            ats_score REAL NOT NULL,
            matched_skills TEXT,
            missing_skills TEXT,
            analysis_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (resume_id) REFERENCES resumes(resume_id)
        );
        INSERT INTO resumes (original_filename, stored_filename, file_path, file_hash)
        VALUES ('old.pdf', 'old_uuid.pdf', 'nonexistent_old.pdf', 'legacy_hash');
        INSERT INTO extracted_resume_data (resume_id, name, skills)
        VALUES (1, 'Legacy Candidate', 'python, sql');
        INSERT INTO ats_analysis (resume_id, job_description, ats_score, matched_skills, missing_skills)
        VALUES (1, 'Data role', 75.0, 'python', 'sql');
    """)
    conn.commit()
    conn.close()

    # Run migration twice to verify idempotency
    create_tables(db_path)
    create_tables(db_path)

    assert count_unassigned_resumes(database_name=db_path) == 1

    _, user_a = create_user("User A", "a@example.com", "passwordA", database_name=db_path)
    _, user_b = create_user("User B", "b@example.com", "passwordB", database_name=db_path)

    # Claim legacy resume into User A
    claimed = claim_unassigned_resumes(user_a["user_id"], database_name=db_path)
    assert claimed == 1
    assert count_unassigned_resumes(database_name=db_path) == 0

    # Both users can independently save a resume with the same file_hash
    res_a = save_resume(
        "same.pdf", "a.pdf", "nonexistent_a.pdf", "shared_hash",
        user_id=user_a["user_id"], database_name=db_path,
    )
    res_b = save_resume(
        "same.pdf", "b.pdf", "nonexistent_b.pdf", "shared_hash",
        user_id=user_b["user_id"], database_name=db_path,
    )
    assert res_a != res_b

    # Strict per-user isolation on reads, hash lookup, and delete
    a_resumes = get_all_resumes(user_id=user_a["user_id"], database_name=db_path)
    b_resumes = get_all_resumes(user_id=user_b["user_id"], database_name=db_path)
    assert len(a_resumes) == 2
    assert len(b_resumes) == 1
    assert get_resume_by_hash("shared_hash", user_id=user_b["user_id"], database_name=db_path)["resume_id"] == res_b

    # User B cannot delete User A's resume
    assert delete_resume(res_a, user_id=user_b["user_id"], database_name=db_path) is False
    # User A can delete their own resume
    save_extracted_data(res_a, "A", "a@example.com", None, ["python"], [], [], database_name=db_path)
    save_ats_analysis(res_a, "JD", 80.0, ["python"], [], database_name=db_path)
    assert delete_resume(res_a, user_id=user_a["user_id"], database_name=db_path) is True
    assert len(get_all_resumes(user_id=user_a["user_id"], database_name=db_path)) == 1
