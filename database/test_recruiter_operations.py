
import sqlite3

import pytest

from database.schema import create_tables
from database.recruiter_operations import (
    create_job,
    get_job_by_id,
    get_all_jobs,
    update_job,
    delete_job,
    add_candidate_to_job,
    get_candidates_for_job,
    update_candidate_status,
)


@pytest.fixture
def test_db(tmp_path):
    db_path = str(tmp_path / "test_resume.db")
    create_tables(db_path)

    conn = sqlite3.connect(db_path)

    conn.execute("""
        INSERT INTO resumes (
            original_filename,
            stored_filename,
            file_path,
            file_hash
        )
        VALUES (?, ?, ?, ?)
    """, (
        "resume.pdf",
        "test_resume.pdf",
        "uploads/resumes/test_resume.pdf",
        "test_hash"
    ))

    conn.commit()
    conn.close()

    return db_path


@pytest.fixture
def sample_job(test_db):
    return create_job(
        title="Junior Data Scientist",
        description="Build machine learning models.",
        required_skills=["Python", "SQL", "Pandas"],
        min_experience=0,
        education="Bachelor's degree",
        database_name=test_db
    )


def test_create_and_get_job(test_db, sample_job):
    job = get_job_by_id(sample_job, database_name=test_db)

    assert job["title"] == "Junior Data Scientist"
    assert job["description"] == "Build machine learning models."
    assert job["status"] == "Active"


def test_get_all_jobs(test_db, sample_job):
    jobs = get_all_jobs(database_name=test_db)

    assert len(jobs) == 1
    assert jobs[0]["job_id"] == sample_job


def test_update_job(test_db, sample_job):
    updated = update_job(
        job_id=sample_job,
        title="Data Scientist",
        description="Updated description.",
        required_skills=["Python", "Machine Learning"],
        min_experience=1,
        education="Bachelor's or Master's",
        database_name=test_db
    )

    job = get_job_by_id(sample_job, database_name=test_db)

    assert updated is True
    assert job["title"] == "Data Scientist"
    assert job["description"] == "Updated description."


def test_deactivate_job(test_db, sample_job):
    update_job(
        job_id=sample_job,
        status="Inactive",
        database_name=test_db
    )

    job = get_job_by_id(sample_job, database_name=test_db)

    assert job["status"] == "Inactive"


def test_add_candidate_to_job(test_db, sample_job):
    added = add_candidate_to_job(
        job_id=sample_job,
        resume_id=1,
        database_name=test_db
    )

    candidates = get_candidates_for_job(
        sample_job,
        database_name=test_db
    )

    assert added is True
    assert len(candidates) == 1
    assert candidates[0]["resume_id"] == 1


def test_prevent_duplicate_candidate_assignment(test_db, sample_job):
    first = add_candidate_to_job(
        sample_job, 1, database_name=test_db
    )

    second = add_candidate_to_job(
        sample_job, 1, database_name=test_db
    )

    assert first is True
    assert second is False


def test_update_candidate_status(test_db, sample_job):
    add_candidate_to_job(
        sample_job, 1, database_name=test_db
    )

    updated = update_candidate_status(
        job_id=sample_job,
        resume_id=1,
        status="Shortlisted",
        database_name=test_db
    )

    candidates = get_candidates_for_job(
        sample_job,
        database_name=test_db
    )

    assert updated is True
    assert candidates[0]["status"] == "Shortlisted"


def test_delete_job_preserves_resume(test_db, sample_job):
    add_candidate_to_job(
        sample_job, 1, database_name=test_db
    )

    deleted = delete_job(
        sample_job,
        database_name=test_db
    )

    conn = sqlite3.connect(test_db)

    resume_count = conn.execute(
        "SELECT COUNT(*) FROM resumes"
    ).fetchone()[0]

    association_count = conn.execute(
        "SELECT COUNT(*) FROM job_candidates"
    ).fetchone()[0]

    conn.close()

    assert deleted is True
    assert resume_count == 1
    assert association_count == 0
