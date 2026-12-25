import os
from database.connection import get_connection


def save_resume(
    original_filename,
    stored_filename,
    file_path,
    file_hash,
    user_id=None,
    database_name=None,
):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO resumes
            (user_id, original_filename, stored_filename, file_path, file_hash)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, original_filename, stored_filename, file_path, file_hash),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_resume_by_hash(file_hash, user_id=None, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        if user_id is None:
            cursor.execute(
                "SELECT * FROM resumes WHERE file_hash = ? AND user_id IS NULL",
                (file_hash,),
            )
        else:
            cursor.execute(
                "SELECT * FROM resumes WHERE file_hash = ? AND user_id = ?",
                (file_hash, user_id),
            )
        return cursor.fetchone()
    finally:
        conn.close()


def save_extracted_data(
    resume_id,
    name,
    email,
    phone,
    skills,
    education,
    experience,
    database_name=None,
):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO extracted_resume_data
            (
                resume_id,
                name,
                email,
                phone,
                skills,
                education,
                experience
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                name,
                email,
                phone,
                ", ".join(skills),
                ", ".join(education),
                ", ".join(experience),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_extracted_data_by_resume_id(resume_id, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM extracted_resume_data WHERE resume_id = ?",
            (resume_id,),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def save_ats_analysis(
    resume_id,
    job_description,
    ats_score,
    matched_skills,
    missing_skills,
    database_name=None,
):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO ats_analysis
            (
                resume_id,
                job_description,
                ats_score,
                matched_skills,
                missing_skills
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                job_description,
                ats_score,
                ", ".join(matched_skills),
                ", ".join(missing_skills),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_existing_ats_analysis(resume_id, job_description, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT *
            FROM ats_analysis
            WHERE resume_id = ?
            AND job_description = ?
            ORDER BY analysis_id DESC
            LIMIT 1
            """,
            (resume_id, job_description),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def get_ats_analyses_by_resume_id(resume_id, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                analysis_id,
                job_description,
                ats_score,
                matched_skills,
                missing_skills,
                analysis_time
            FROM ats_analysis
            WHERE resume_id = ?
            ORDER BY analysis_time DESC, analysis_id DESC
            """,
            (resume_id,),
        )
        return cursor.fetchall()
    finally:
        conn.close()


def get_all_resumes(user_id=None, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()
        if user_id is None:
            cursor.execute(
                """
                SELECT
                    resume_id,
                    user_id,
                    original_filename,
                    stored_filename,
                    file_path,
                    upload_time
                FROM resumes
                WHERE user_id IS NULL
                ORDER BY upload_time DESC
                """
            )
        else:
            cursor.execute(
                """
                SELECT
                    resume_id,
                    user_id,
                    original_filename,
                    stored_filename,
                    file_path,
                    upload_time
                FROM resumes
                WHERE user_id = ?
                ORDER BY upload_time DESC
                """,
                (user_id,),
            )
        return cursor.fetchall()
    finally:
        conn.close()


def delete_resume(resume_id, user_id=None, database_name=None):
    conn = get_connection(database_name)
    try:
        cursor = conn.cursor()

        # Verify ownership before deleting the database record
        if user_id is None:
            cursor.execute(
                "SELECT file_path FROM resumes WHERE resume_id = ? AND user_id IS NULL",
                (resume_id,),
            )
        else:
            cursor.execute(
                "SELECT file_path FROM resumes WHERE resume_id = ? AND user_id = ?",
                (resume_id, user_id),
            )

        resume = cursor.fetchone()
        if not resume:
            return False

        file_path = resume["file_path"]

        cursor.execute(
            "DELETE FROM extracted_resume_data WHERE resume_id = ?",
            (resume_id,),
        )
        cursor.execute(
            "DELETE FROM ats_analysis WHERE resume_id = ?",
            (resume_id,),
        )
        cursor.execute(
            "DELETE FROM resumes WHERE resume_id = ?",
            (resume_id,),
        )

        remaining = cursor.execute(
            "SELECT COUNT(*) FROM resumes WHERE file_path = ?",
            (file_path,),
        ).fetchone()[0]
        conn.commit()
    finally:
        conn.close()

    if remaining == 0 and file_path and os.path.exists(file_path):
        os.remove(file_path)

    return True
