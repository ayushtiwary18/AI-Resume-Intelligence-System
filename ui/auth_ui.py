import streamlit as st

from database.auth import (
    authenticate_user,
    create_user,
)


_USER_SESSION_KEYS = (
    "auth_user",
    "active_resume_id",
    "ats_results_by_resume",
    "auto_results_by_resume",
    "ai_rewrite_by_resume",
    "ai_prep_by_resume",
    "last_processed_upload",
    "post_login_page",
)


def init_auth_state():
    """Ensure authentication and navigation state keys exist."""
    if "auth_user" not in st.session_state:
        st.session_state["auth_user"] = None
    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "home"
    if "post_login_page" not in st.session_state:
        st.session_state["post_login_page"] = None


def is_authenticated():
    """Return True only when a user is signed in."""
    init_auth_state()
    return bool(st.session_state["auth_user"])


def get_current_user():
    """Return the logged-in user dict or None."""
    init_auth_state()
    return st.session_state["auth_user"]


def get_current_user_id():
    """Return the logged-in user_id or None."""
    user = get_current_user()
    return user["user_id"] if user else None


def clear_user_session(redirect_page="home"):
    """Clear active user and all user-scoped cached session results."""
    for key in _USER_SESSION_KEYS:
        st.session_state.pop(key, None)
    st.session_state["auth_user"] = None
    st.session_state["nav_page"] = redirect_page
    st.session_state["post_login_page"] = None


def _complete_login(user):
    """Store authenticated user and route to intended page (or ATS Analyzer)."""
    target_page = st.session_state.get("post_login_page") or "ats"
    clear_user_session(redirect_page=target_page)
    st.session_state["auth_user"] = user
    st.rerun()


def _render_auth_forms(default_tab="login", database_name=None, key_prefix="page"):
    """Render Log In and Create Account tabbed forms."""
    tab_labels = (
        ["Create Account", "Log In"]
        if default_tab == "signup"
        else ["Log In", "Create Account"]
    )
    tab_a, tab_b = st.tabs(tab_labels)
    login_tab = tab_b if default_tab == "signup" else tab_a
    signup_tab = tab_a if default_tab == "signup" else tab_b

    with login_tab:
        with st.form(f"{key_prefix}_login_form"):
            login_email = st.text_input(
                "Email",
                placeholder="you@example.com",
                key=f"{key_prefix}_login_email",
            )
            login_password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key=f"{key_prefix}_login_password",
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
                _complete_login(result)
            else:
                st.error(result)

    with signup_tab:
        with st.form(f"{key_prefix}_signup_form"):
            signup_name = st.text_input(
                "Full Name",
                placeholder="Ayush Kumar Tiwary",
                key=f"{key_prefix}_signup_name",
            )
            signup_email = st.text_input(
                "Email",
                placeholder="you@example.com",
                key=f"{key_prefix}_signup_email",
            )
            signup_password = st.text_input(
                "Password",
                type="password",
                placeholder="At least 6 characters",
                key=f"{key_prefix}_signup_password",
            )
            signup_confirm = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your password",
                key=f"{key_prefix}_signup_confirm",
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
                    _complete_login(result)
                else:
                    st.error(result)


@st.dialog("Log In to Continue")
def show_login_dialog(
    message="Please log in or create a free account to continue.",
    default_tab="login",
    target_page=None,
    database_name=None,
):
    """Pop up a modal Login / Create Account dialog when an unauthenticated user clicks an action."""
    if target_page:
        st.session_state["post_login_page"] = target_page
    if message:
        st.info(message)
    _render_auth_forms(
        default_tab=default_tab,
        database_name=database_name,
        key_prefix="modal",
    )


def render_auth_page(default_tab="login", message=None, database_name=None):
    """Render a centered Login / Create Account card inside the website layout."""
    _, center_col, _ = st.columns([1, 2.1, 1])
    with center_col:
        if message:
            st.info(message)

        with st.container(border=True):
            st.markdown(
                '<h3 style="margin-top:0; margin-bottom:0.2rem; color:#0F172A;">'
                'Welcome to Resume<span style="color:#2563EB;">AI</span></h3>'
                '<p style="color:#64748B; font-size:0.9rem; margin-bottom:1rem;">'
                'Sign in or create a free account to analyze resumes, get tailored edits, '
                'and practice interview questions.</p>',
                unsafe_allow_html=True,
            )
            _render_auth_forms(
                default_tab=default_tab,
                database_name=database_name,
                key_prefix="page",
            )
