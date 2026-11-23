
import streamlit as st

from database.operations import (
    get_all_resumes,
    get_extracted_data_by_resume_id
)

from database.recruiter_operations import (
    create_job,
    get_job_by_id,
    get_all_jobs,
    update_job,
    delete_job,
    add_candidate_to_job,
    get_candidates_for_job,
    update_candidate_status
)


def render_job_management():

    st.subheader("Job Management")

    with st.expander("Create New Job", expanded=False):

        with st.form("create_job_form"):

            title = st.text_input("Job Title")
            description = st.text_area("Job Description")

            skills = st.text_input(
                "Required Skills",
                placeholder="Python, SQL, Pandas"
            )

            experience = st.number_input(
                "Minimum Experience (Years)",
                min_value=0.0,
                max_value=50.0,
                value=0.0,
                step=0.5
            )

            education = st.text_input(
                "Education Requirements"
            )

            submitted = st.form_submit_button(
                "Create Job",
                use_container_width=True
            )

            if submitted:

                if not title.strip() or not description.strip():
                    st.error("Job title and description are required.")

                else:
                    try:
                        job_id = create_job(
                            title=title,
                            description=description,
                            required_skills=[
                                skill.strip()
                                for skill in skills.split(",")
                                if skill.strip()
                            ],
                            min_experience=experience,
                            education=education
                        )

                        st.success(
                            f"Job created successfully. Job ID: {job_id}"
                        )
                        st.rerun()

                    except Exception as error:
                        st.error(f"Could not create job: {error}")

    jobs = get_all_jobs()

    if not jobs:
        st.info("No job openings have been created yet.")
        return

    st.divider()
    st.markdown("### Existing Job Openings")

    selected_job_id = st.selectbox(
        "Select Job",
        options=[job["job_id"] for job in jobs],
        format_func=lambda job_id: next(
            f'{job["title"]} ({job["status"]})'
            for job in jobs
            if job["job_id"] == job_id
        ),
        key="manage_job_selection"
    )

    job = get_job_by_id(selected_job_id)

    if job is None:
        st.error("Job not found.")
        return

    with st.form("edit_job_form"):

        st.markdown("#### Edit Job Details")

        title = st.text_input(
            "Job Title",
            value=job["title"]
        )

        description = st.text_area(
            "Job Description",
            value=job["description"]
        )

        skills = st.text_input(
            "Required Skills",
            value=job["required_skills"] or ""
        )

        experience = st.number_input(
            "Minimum Experience",
            min_value=0.0,
            max_value=50.0,
            value=float(job["min_experience"] or 0),
            step=0.5
        )

        education = st.text_input(
            "Education Requirements",
            value=job["education"] or ""
        )

        status = st.selectbox(
            "Job Status",
            ["Active", "Inactive"],
            index=0 if job["status"] == "Active" else 1
        )

        updated = st.form_submit_button(
            "Save Changes",
            use_container_width=True
        )

        if updated:

            if not title.strip() or not description.strip():
                st.error("Job title and description are required.")

            else:
                try:
                    success = update_job(
                        job_id=selected_job_id,
                        title=title,
                        description=description,
                        required_skills=[
                            skill.strip()
                            for skill in skills.split(",")
                            if skill.strip()
                        ],
                        min_experience=experience,
                        education=education,
                        status=status
                    )

                    if success:
                        st.success("Job updated successfully.")
                        st.rerun()
                    else:
                        st.warning("No changes were made.")

                except Exception as error:
                    st.error(f"Could not update job: {error}")

    st.divider()

    st.markdown("#### Permanently Delete Job")

    st.warning(
        "Deleting a job also deletes its job-candidate associations. "
        "Candidate resumes and ATS history will remain."
    )

    confirmed = st.checkbox(
        "I understand that this action cannot be undone.",
        key=f"confirm_delete_{selected_job_id}"
    )

    if st.button(
        "Delete Job Permanently",
        disabled=not confirmed,
        type="primary",
        key=f"delete_job_{selected_job_id}"
    ):

        try:
            deleted = delete_job(selected_job_id)

            if deleted:
                st.success("Job permanently deleted.")
                st.rerun()
            else:
                st.error("Job could not be found.")

        except Exception as error:
            st.error(f"Could not delete job: {error}")


def render_candidate_management():

    st.subheader("Candidate Management")

    resumes = get_all_resumes()

    if not resumes:
        st.info("No candidate resumes are available.")
        return

    resume_ids = [resume["resume_id"] for resume in resumes]

    selected_resume_id = st.selectbox(
        "Select Candidate Resume",
        options=resume_ids,
        format_func=lambda resume_id: next(
            resume["original_filename"]
            for resume in resumes
            if resume["resume_id"] == resume_id
        ),
        key="candidate_resume_selection"
    )

    resume = next(
        resume for resume in resumes
        if resume["resume_id"] == selected_resume_id
    )

    profile = get_extracted_data_by_resume_id(selected_resume_id)

    st.markdown("### Candidate Profile")

    st.write("**Resume:**", resume["original_filename"])
    st.write("**Uploaded:**", resume["upload_time"])

    if profile is None:
        st.warning("No extracted candidate profile is available.")
        return

    st.write("**Name:**", profile["name"] or "Not detected")
    st.write("**Email:**", profile["email"] or "Not detected")
    st.write("**Phone:**", profile["phone"] or "Not detected")

    st.markdown("#### Skills")
    st.write(profile["skills"] or "Not available")

    st.markdown("#### Education")
    st.write(profile["education"] or "Not available")

    st.markdown("#### Experience")
    st.write(profile["experience"] or "Not available")


def render_job_applications():

    st.subheader("Job Applications")

    jobs = get_all_jobs()

    if not jobs:
        st.info("Create a job opening before assigning candidates.")
        return

    selected_job_id = st.selectbox(
        "Select Job Opening",
        options=[job["job_id"] for job in jobs],
        format_func=lambda job_id: next(
            f'{job["title"]} ({job["status"]})'
            for job in jobs
            if job["job_id"] == job_id
        ),
        key="application_job_selection"
    )

    job = get_job_by_id(selected_job_id)

    st.write("**Job Description:**", job["description"])
    st.write("**Required Skills:**", job["required_skills"] or "Not specified")

    if job["status"] == "Active":

        resumes = get_all_resumes()

        if resumes:

            with st.form("assign_candidate_form"):

                selected_resume_id = st.selectbox(
                    "Select Candidate",
                    options=[
                        resume["resume_id"]
                        for resume in resumes
                    ],
                    format_func=lambda resume_id: next(
                        resume["original_filename"]
                        for resume in resumes
                        if resume["resume_id"] == resume_id
                    )
                )

                submitted = st.form_submit_button(
                    "Add Candidate to Job",
                    use_container_width=True
                )

                if submitted:

                    try:
                        added = add_candidate_to_job(
                            job_id=selected_job_id,
                            resume_id=selected_resume_id
                        )

                        if added:
                            st.success("Candidate added successfully.")
                            st.rerun()
                        else:
                            st.warning(
                                "Candidate is already assigned to this job."
                            )

                    except Exception as error:
                        st.error(f"Could not assign candidate: {error}")

        else:
            st.info("Upload resumes before assigning candidates.")

    else:
        st.info("This job is inactive. New candidates cannot be assigned.")

    st.divider()

    st.markdown("### Candidates Assigned to This Job")

    candidates = get_candidates_for_job(selected_job_id)

    if not candidates:
        st.info("No candidates have been assigned to this job.")
        return

    for candidate in candidates:

        name = candidate["name"] or candidate["original_filename"]

        with st.expander(
            f'{name} — {candidate["status"]}'
        ):

            st.write("**Email:**", candidate["email"] or "Not detected")
            st.write("**Phone:**", candidate["phone"] or "Not detected")
            st.write("**Skills:**", candidate["skills"] or "Not available")
            st.write("**Education:**", candidate["education"] or "Not available")
            st.write("**Experience:**", candidate["experience"] or "Not available")

            new_status = st.selectbox(
                "Recruitment Status",
                [
                    "New",
                    "Reviewed",
                    "Shortlisted",
                    "Rejected"
                ],
                index=[
                    "New",
                    "Reviewed",
                    "Shortlisted",
                    "Rejected"
                ].index(candidate["status"]),
                key=f'candidate_status_{selected_job_id}_{candidate["resume_id"]}'
            )

            if st.button(
                "Update Status",
                key=f'update_status_{selected_job_id}_{candidate["resume_id"]}'
            ):

                try:
                    success = update_candidate_status(
                        job_id=selected_job_id,
                        resume_id=candidate["resume_id"],
                        status=new_status
                    )

                    if success:
                        st.success("Candidate status updated.")
                        st.rerun()
                    else:
                        st.error("Candidate status could not be updated.")

                except Exception as error:
                    st.error(f"Could not update status: {error}")


def render_recruiter_portal():

    st.title("Recruiter Portal")

    st.caption(
        "Manage job openings, review candidate profiles "
        "and track recruitment progress."
    )

    jobs_tab, candidates_tab, applications_tab = st.tabs([
        "Job Management",
        "Candidates",
        "Job Applications"
    ])

    with jobs_tab:
        render_job_management()

    with candidates_tab:
        render_candidate_management()

    with applications_tab:
        render_job_applications()
