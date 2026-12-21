import html
import streamlit as st

from database.auth import (
    authenticate_user,
    claim_unassigned_resumes,
    count_unassigned_resumes,
    create_user,
)
from ui.components import render_hero


_USER_SESSION_KEYS = (
    "auth_user",
    "is_guest",
    "active_resume_id",
    "ats_results_by_resume",
    "auto_results_by_resume",
    "ai_rewrite_by_resume",
    "ai_prep_by_resume",
    "last_processed_upload",
)


def init_auth_state():
    """Ensure authentication state keys exist in Streamlit session state."""
    if "auth_user" not in st.session_state:
        st.session_state["auth_user"] = None
    if "is_guest" not in st.session_state:
        st.session_state["is_guest"] = False


def is_authenticated_or_guest():
    """Return True if the user is logged in or actively using Guest Mode."""
    init_auth_state()
    return bool(st.session_state["auth_user"] or st.session_state["is_guest"])


def get_current_user():
    """Return the logged-in user dict or None (guest / signed out)."""
    init_auth_state()
    return st.session_state["auth_user"]


def get_current_user_id():
    """Return the logged-in user_id or None (guest / signed out)."""
    user = get_current_user()
    return user["user_id"] if user else None


def clear_user_session():
    """Clear active user, guest flag, and user-scoped cached session results."""
    for key in _USER_SESSION_KEYS:
        st.session_state.pop(key, None)
    st.session_state["auth_user"] = None
    st.session_state["is_guest"] = False


def _set_logged_in_user(user):
    """Switch session cleanly to a newly authenticated user."""
    clear_user_session()
    st.session_state["auth_user"] = user
    st.session_state["is_guest"] = False


def render_auth_gate(database_name=None):
    """
    Render a clean Login / Create Account screen with an optional
    Continue as Guest button matching the application theme.
    """
    render_hero(
        "AI Resume Intelligence System",
        "Sign in to save your resumes, ATS analysis history, and interview prep privately — or continue as a guest.",
        badge_text="Secure Local Accounts • Salted PBKDF2 Password Hashing",
    )

    _, center_col, _ = st.columns([1, 2.2, 1])
    with center_col:
        with st.container(border=True):
            login_tab, signup_tab = st.tabs(["Log In", "Create Account"])

            with login_tab:
                with st.form("login_form"):
                    login_email = st.text_input(
                        "Email",
                        placeholder="you@example.com",
                        key="login_email_input",
                    )
                    login_password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                        key="login_password_input",
                    )
                    submitted_login = st.form_submit_button(
                        "Log In",
                        type="primary",
                        use_container_width=True,
                    )

                if submitted_login:
                    ok, result = authenticate_user(
                        login_email,
                        login_password,
                        database_name=database_name,
                    )
                    if ok:
                        _set_logged_in_user(result)
                        st.rerun()
                    else:
                        st.error(result)

            with signup_tab:
                unassigned_count = count_unassigned_resumes(database_name=database_name)
                with st.form("signup_form"):
                    signup_name = st.text_input(
                        "Full Name",
                        placeholder="Ayush Kumar Tiwary",
                        key="signup_name_input",
                    )
                    signup_email = st.text_input(
                        "Email",
                        placeholder="you@example.com",
                        key="signup_email_input",
                    )
                    signup_password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="At least 6 characters",
                        key="signup_password_input",
                    )
                    signup_confirm = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter your password",
                        key="signup_confirm_input",
                    )
                    claim_existing = False
                    if unassigned_count > 0:
                        claim_existing = st.checkbox(
                            f"Import {unassigned_count} existing guest resume(s) into my account",
                            value=True,
                            key="signup_claim_existing",
                        )
                    submitted_signup = st.form_submit_button(
                        "Create Account",
                        type="primary",
                        use_container_width=True,
                    )

                if submitted_signup:
                    if signup_password != signup_confirm:
                        st.error("Passwords do not match.")
                    else:
                        ok, result = create_user(
                            signup_name,
                            signup_email,
                            signup_password,
                            database_name=database_name,
                        )
                        if ok:
                            if claim_existing:
                                claim_unassigned_resumes(
                                    result["user_id"],
                                    database_name=database_name,
                                )
                            _set_logged_in_user(result)
                            st.rerun()
                        else:
                            st.error(result)

            st.divider()
            if st.button("Continue as Guest", use_container_width=True, key="continue_as_guest_btn"):
                clear_user_session()
                st.session_state["is_guest"] = True
                st.rerun()
            st.caption("Guest mode lets you try the app without creating an account.")


def render_sidebar_account():
    """Render the signed-in account summary and Log Out / Sign In action in the sidebar."""
    user = get_current_user()
    with st.sidebar:
        if user:
            safe_name = html.escape(user["name"])
            safe_email = html.escape(user["email"])
            st.markdown(
                f"""
                <div class="section-card" style="padding: 0.65rem 0.8rem; margin-bottom: 0.5rem;">
                    <div style="font-size: 0.86rem; font-weight: 600; color: #0F172A;">{safe_name}</div>
                    <div style="font-size: 0.76rem; color: #64748B; word-break: break-all;">{safe_email}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Log Out", use_container_width=True, key="sidebar_logout_btn"):
                clear_user_session()
                st.rerun()
        else:
            st.caption("Guest Session · Resumes are shared locally until you sign in.")
            if st.button("Log In / Sign Up", use_container_width=True, key="sidebar_signin_btn"):
                clear_user_session()
                st.rerun()
        st.divider()
