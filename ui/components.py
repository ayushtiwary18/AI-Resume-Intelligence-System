import html
import streamlit as st


CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }

    .hero-card {
        background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 60%, #0EA5E9 100%);
        color: #FFFFFF;
        padding: 1.5rem 1.75rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(37, 99, 235, 0.16);
    }

    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
        color: #FFFFFF;
    }

    .hero-subtitle {
        font-size: 0.95rem;
        margin: 0;
        color: rgba(255, 255, 255, 0.9);
        line-height: 1.45;
    }

    .hero-badge {
        display: inline-block;
        margin-top: 0.8rem;
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #FFFFFF;
        padding: 0.28rem 0.75rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 500;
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

    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        border-bottom: 1px solid #E2E8F0;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 0.55rem 1rem;
        border-radius: 8px 8px 0 0;
        font-weight: 500;
    }
</style>
"""


def inject_custom_css():
    """Apply shared SaaS styling to the active Streamlit page."""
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


def render_sidebar_navigation():
    """Render clean brand header in the sidebar above workspace controls."""
    with st.sidebar:
        st.markdown("### Resume AI Studio")
        st.caption("ATS Scoring • Resume Coach • Interview Prep")
        st.divider()
