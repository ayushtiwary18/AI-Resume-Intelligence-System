
from database.connection import get_connection


VALID_JOB_STATUSES = {"Active", "Inactive"}

VALID_CANDIDATE_STATUSES = {
    "New",
    "Reviewed",
    "Shortlisted",
    "Rejected"
}


def create_job(
    title,
    description,
    required_skills=None,
    min_experience=None,
    education=None,
    database_name=None
):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO jobs (
                title,
                description,
                required_skills,
                min_experience,
                education
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            title.strip(),
            description.strip(),
            ", ".join(required_skills or []),
            min_experience,
            education
        ))

        conn.commit()
        return cursor.lastrowid

    finally:
        conn.close()


def get_job_by_id(job_id, database_name=None):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM jobs
            WHERE job_id = ?
        """, (job_id,))

        return cursor.fetchone()

    finally:
        conn.close()


def get_all_jobs(status=None, database_name=None):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        if status is not None:
            if status not in VALID_JOB_STATUSES:
                raise ValueError("Invalid job status.")

            cursor.execute("""
                SELECT *
                FROM jobs
                WHERE status = ?
                ORDER BY created_at DESC
            """, (status,))

        else:
            cursor.execute("""
                SELECT *
                FROM jobs
                ORDER BY created_at DESC
            """)

        return cursor.fetchall()

    finally:
        conn.close()


def update_job(
    job_id,
    title=None,
    description=None,
    required_skills=None,
    min_experience=None,
    education=None,
    status=None,
    database_name=None
):
    updates = {}

    if title is not None:
        if not title.strip():
            raise ValueError("Job title cannot be empty.")
        updates["title"] = title.strip()

    if description is not None:
        if not description.strip():
            raise ValueError("Job description cannot be empty.")
        updates["description"] = description.strip()

    if required_skills is not None:
        updates["required_skills"] = ", ".join(required_skills)

    if min_experience is not None:
        if min_experience < 0:
            raise ValueError("Experience cannot be negative.")
        updates["min_experience"] = min_experience

    if education is not None:
        updates["education"] = education

    if status is not None:
        if status not in VALID_JOB_STATUSES:
            raise ValueError("Invalid job status.")
        updates["status"] = status

    if not updates:
        return False

    updates["updated_at"] = "CURRENT_TIMESTAMP"

    set_clause = ", ".join(
        f"{column} = ?" if column != "updated_at"
        else "updated_at = CURRENT_TIMESTAMP"
        for column in updates
    )

    values = [
        value for column, value in updates.items()
        if column != "updated_at"
    ]

    values.append(job_id)

    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute(
            f"""
            UPDATE jobs
            SET {set_clause}
            WHERE job_id = ?
            """,
            values
        )

        conn.commit()
        return cursor.rowcount > 0

    finally:
        conn.close()


def delete_job(job_id, database_name=None):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM jobs
            WHERE job_id = ?
        """, (job_id,))

        conn.commit()
        return cursor.rowcount > 0

    finally:
        conn.close()


def add_candidate_to_job(
    job_id,
    resume_id,
    database_name=None
):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO job_candidates (
                job_id,
                resume_id
            )
            VALUES (?, ?)
        """, (job_id, resume_id))

        conn.commit()
        return True

    except Exception as error:
        if isinstance(error, __import__("sqlite3").IntegrityError):
            return False
        raise

    finally:
        conn.close()


def get_candidates_for_job(job_id, database_name=None):
    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                jc.id,
                jc.job_id,
                jc.resume_id,
                jc.status,
                jc.added_at,
                r.original_filename,
                r.upload_time,
                erd.name,
                erd.email,
                erd.phone,
                erd.skills,
                erd.education,
                erd.experience
            FROM job_candidates AS jc
            JOIN resumes AS r
                ON jc.resume_id = r.resume_id
            LEFT JOIN extracted_resume_data AS erd
                ON jc.resume_id = erd.resume_id
            WHERE jc.job_id = ?
            ORDER BY jc.added_at DESC
        """, (job_id,))

        return cursor.fetchall()

    finally:
        conn.close()


def update_candidate_status(
    job_id,
    resume_id,
    status,
    database_name=None
):
    if status not in VALID_CANDIDATE_STATUSES:
        raise ValueError("Invalid candidate status.")

    conn = get_connection(database_name)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE job_candidates
            SET status = ?
            WHERE job_id = ?
            AND resume_id = ?
        """, (status, job_id, resume_id))

        conn.commit()
        return cursor.rowcount > 0

    finally:
        conn.close()
