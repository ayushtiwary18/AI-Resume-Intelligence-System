import html
import streamlit as st


CUSTOM_CSS = """
<style>
    /* Shared Animation Keyframes */
    @keyframes fadeSlideUp {
        from {
            opacity: 0;
            transform: translateY(14px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes fadeSlideDown {
        from {
            opacity: 0;
            transform: translateY(-10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes gradientShift {
        0% {
            background-position: 0% 50%;
        }
        50% {
            background-position: 100% 50%;
        }
        100% {
            background-position: 0% 50%;
        }
    }

    @keyframes chipPop {
        from {
            opacity: 0;
            transform: scale(0.92);
        }
        to {
            opacity: 1;
            transform: scale(1);
        }
    }

    /* Hide default Streamlit sidebar & header chrome for a true website layout */
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: none !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 0.5rem !important;
        min-height: 0.5rem !important;
    }

    .block-container {
        padding-top: 0.9rem;
        padding-bottom: 2.5rem;
        max-width: 1220px;
    }

    /* Top Website Navigation Bar */
    .st-key-top_navbar {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 0.55rem 1rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
        animation: fadeSlideDown 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
    }

    .st-key-top_navbar [data-testid="stHorizontalBlock"] {
        align-items: center;
    }

    .st-key-top_navbar .stButton button {
        border-radius: 9px;
        font-weight: 500;
        font-size: 0.9rem;
        padding: 0.42rem 0.78rem;
        white-space: nowrap;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease;
    }

    .st-key-top_navbar .stButton button:hover {
        transform: translateY(-1px);
    }

    .st-key-top_navbar .stButton button:active {
        transform: scale(0.97);
    }

    .st-key-top_navbar [data-testid="stPopover"] button {
        border-radius: 999px;
        border: 1px solid #CBD5E1;
        background: #F8FAFC;
        color: #0F172A;
        font-weight: 600;
        font-size: 0.86rem;
        padding: 0.38rem 0.85rem;
    }

    .nav-brand {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1.12rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: #0F172A;
        white-space: nowrap;
        padding: 0.1rem 0;
    }

    .nav-brand-dot {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        border-radius: 8px;
        background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
        color: #FFFFFF;
        font-size: 0.85rem;
        font-weight: 800;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }

    .nav-brand:hover .nav-brand-dot {
        transform: rotate(-6deg) scale(1.08);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
    }

    .nav-brand-accent {
        color: #2563EB;
    }

    /* Compact Resume Workspace Bar */
    .st-key-resume_toolbar {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.65rem 1rem;
        margin-bottom: 1.1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }

    .st-key-resume_toolbar [data-testid="stHorizontalBlock"] {
        align-items: center;
    }

    .hero-card {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 48%, #2563EB 100%);
        background-size: 200% 200%;
        color: #FFFFFF;
        padding: 2rem 2.1rem;
        border-radius: 16px;
        margin-bottom: 1.4rem;
        box-shadow: 0 12px 30px rgba(30, 58, 138, 0.18);
        animation: fadeSlideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) both, gradientShift 10s ease infinite;
    }

    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        margin: 0 0 0.45rem 0;
        letter-spacing: -0.025em;
        color: #FFFFFF;
    }

    .hero-subtitle {
        font-size: 1rem;
        margin: 0;
        color: rgba(255, 255, 255, 0.9);
        line-height: 1.5;
        max-width: 760px;
    }

    .hero-badge {
        display: inline-block;
        margin-top: 0.9rem;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #FFFFFF;
        padding: 0.3rem 0.8rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 500;
    }

    .feature-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.25rem 1.3rem;
        height: 100%;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
        animation: fadeSlideUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s ease, border-color 0.25s ease;
    }

    .feature-card:hover {
        transform: translateY(-5px);
        border-color: #93C5FD;
        box-shadow: 0 14px 28px rgba(37, 99, 235, 0.12);
    }

    .feature-icon {
        display: inline-block;
        font-size: 1.35rem;
        margin-bottom: 0.45rem;
        transition: transform 0.25s ease;
    }

    .feature-card:hover .feature-icon {
        transform: scale(1.16) rotate(-4deg);
    }

    .feature-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 0.35rem 0;
    }

    .feature-desc {
        font-size: 0.9rem;
        color: #475569;
        margin: 0;
        line-height: 1.5;
    }

    .step-strip {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin-top: 1rem;
    }

    .step-number {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background: #DBEAFE;
        color: #1D4ED8;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 0.4rem;
    }

    .section-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.1rem 1.25rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }

    .chip-wrap {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin: 0.4rem 0 0.75rem 0;
    }

    .chip {
        display: inline-flex;
        align-items: center;
        padding: 0.26rem 0.7rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 500;
        line-height: 1.3;
        animation: chipPop 0.3s ease both;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    .chip:hover {
        transform: translateY(-2px) scale(1.03);
        box-shadow: 0 4px 10px rgba(15, 23, 42, 0.08);
    }

    .chip-neutral {
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
    }

    .chip-matched {
        background: #ECFDF5;
        color: #047857;
        border: 1px solid #A7F3D0;
    }

    .chip-missing {
        background: #FEF2F2;
        color: #B91C1C;
        border: 1px solid #FECACA;
    }

    .suggestion-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left-width: 4px;
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
        animation: fadeSlideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .suggestion-card:hover {
        transform: translateX(4px);
        box-shadow: 0 8px 20px rgba(15, 23, 42, 0.07);
    }

    .priority-high {
        border-left-color: #DC2626;
    }

    .priority-medium {
        border-left-color: #D97706;
    }

    .priority-low {
        border-left-color: #2563EB;
    }

    .priority-pill {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        padding: 0.16rem 0.5rem;
        border-radius: 6px;
        margin-right: 0.45rem;
    }

    .pill-high {
        background: #FEE2E2;
        color: #991B1B;
    }

    .pill-medium {
        background: #FEF3C7;
        color: #92400E;
    }

    .pill-low {
        background: #DBEAFE;
        color: #1E40AF;
    }

    .suggestion-category {
        font-weight: 600;
        color: #0F172A;
        font-size: 0.92rem;
    }

    .suggestion-issue {
        margin: 0.4rem 0 0.25rem 0;
        color: #1E293B;
        font-size: 0.92rem;
    }

    .suggestion-action {
        margin: 0;
        color: #475569;
        font-size: 0.88rem;
    }

    .suggestion-example {
        margin-top: 0.45rem;
        padding: 0.45rem 0.7rem;
        background: #F8FAFC;
        border-radius: 6px;
        color: #334155;
        font-size: 0.82rem;
    }

    .site-footer {
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid #E2E8F0;
        text-align: center;
        color: #64748B;
        font-size: 0.82rem;
    }

    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        animation: fadeSlideUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
    }

    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: #CBD5E1;
        box-shadow: 0 10px 20px rgba(15, 23, 42, 0.06);
    }

    .st-key-resume_toolbar {
        animation: fadeSlideUp 0.4s ease both;
    }

    .stButton button {
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    .stButton button:hover {
        transform: translateY(-1px);
    }

    .stButton button:active {
        transform: scale(0.98);
    }

    [data-testid="stProgress"] > div > div > div {
        transition: width 0.6s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        border-bottom: 1px solid #E2E8F0;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 0.55rem 1rem;
        border-radius: 8px 8px 0 0;
        font-weight: 500;
        transition: color 0.18s ease, background-color 0.18s ease;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }
</style>
"""


def inject_custom_css():
    """Apply shared website styling to the active Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_hero(title, subtitle, badge_text=None):
    """Render a clean gradient header card with an optional status badge."""
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    badge_html = (
        f'<div class="hero-badge">{html.escape(badge_text)}</div>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-title">{safe_title}</div>
            <p class="hero-subtitle">{safe_subtitle}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feature_card(icon, title, description):
    """Render a polished feature card for the landing page."""
    st.markdown(
        f"""
        <div class="feature-card">
            <div class="feature-icon">{html.escape(icon)}</div>
            <div class="feature-title">{html.escape(title)}</div>
            <p class="feature-desc">{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_skill_chips_html(skills, variant="neutral"):
    """Build escaped HTML for styled skill chips."""
    if not skills:
        return ""
    css_class = {
        "matched": "chip-matched",
        "missing": "chip-missing",
        "neutral": "chip-neutral",
    }.get(variant, "chip-neutral")
    items = "".join(
        f'<span class="chip {css_class}">{html.escape(str(skill).title())}</span>'
        for skill in skills
    )
    return f'<div class="chip-wrap">{items}</div>'


def render_skill_chips(skills, variant="neutral", empty_message="None"):
    """Render skills as scannable pill tags or display an info fallback."""
    if not skills:
        st.caption(empty_message)
        return
    st.markdown(build_skill_chips_html(skills, variant=variant), unsafe_allow_html=True)


def render_suggestion_card(item):
    """Render a prioritized resume improvement suggestion card."""
    priority = item.get("priority", "Low")
    level = priority.lower() if priority.lower() in ("high", "medium", "low") else "low"
    category = html.escape(str(item.get("category", "General")))
    issue = html.escape(str(item.get("issue", "")))
    action = html.escape(str(item.get("action", "")))
    example = item.get("example")
    example_html = (
        f'<div class="suggestion-example"><strong>Example:</strong> {html.escape(str(example))}</div>'
        if example
        else ""
    )

    st.markdown(
        f"""
        <div class="suggestion-card priority-{level}">
            <div>
                <span class="priority-pill pill-{level}">{html.escape(priority)}</span>
                <span class="suggestion-category">{category}</span>
            </div>
            <p class="suggestion-issue">{issue}</p>
            <p class="suggestion-action"><strong>Recommended change:</strong> {action}</p>
            {example_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_navbar(active_page, user=None, on_navigate=None, on_logout=None):
    """
    Render a full-width top navigation bar resembling a standard web app:
    brand on the left, page links in the center, and Log In / Sign Up or
    user account menu in the top-right corner.
    """
    def _nav(target):
        if on_navigate:
            on_navigate(target)
        else:
            st.session_state["nav_page"] = target
            st.rerun()

    nav_items = [
        ("home", "Home"),
        ("ats", "ATS Analyzer"),
        ("coach", "Resume Coach"),
        ("interview", "Interview Prep"),
        ("history", "Profile & History"),
    ]

    with st.container(key="top_navbar"):
        cols = st.columns([2.2, 0.95, 1.35, 1.35, 1.4, 1.55, 2.3], vertical_alignment="center")

        with cols[0]:
            st.markdown(
                '<div class="nav-brand">'
                '<span class="nav-brand-dot">R</span>'
                '<span>Resume<span class="nav-brand-accent">AI</span></span>'
                '</div>',
                unsafe_allow_html=True,
            )

        for idx, (page_key, label) in enumerate(nav_items, start=1):
            with cols[idx]:
                is_active = active_page == page_key
                if st.button(
                    label,
                    key=f"nav_btn_{page_key}",
                    type="primary" if is_active else "tertiary",
                    use_container_width=True,
                ):
                    _nav(page_key)

        with cols[6]:
            if user:
                first_name = (user.get("name") or "Account").strip().split()[0]
                with st.popover(f"👤 {first_name}", use_container_width=True):
                    st.markdown(f"**{user['name']}**")
                    st.caption(user["email"])
                    st.divider()
                    if st.button("Log Out", key="navbar_logout_btn", use_container_width=True):
                        if on_logout:
                            on_logout()
            else:
                b1, b2 = st.columns(2, gap="small")
                with b1:
                    if st.button(
                        "Log In",
                        key="navbar_login_btn",
                        type="primary" if active_page == "login" else "secondary",
                        use_container_width=True,
                    ):
                        _nav("login")
                with b2:
                    if st.button(
                        "Sign Up",
                        key="navbar_signup_btn",
                        type="primary" if active_page != "login" else "secondary",
                        use_container_width=True,
                    ):
                        _nav("signup")


def render_footer():
    """Render a subtle website footer."""
    st.markdown(
        '<div class="site-footer">'
        'AI Resume Intelligence System · ATS Scoring, Resume Coaching &amp; Interview Prep'
        '</div>',
        unsafe_allow_html=True,
    )
