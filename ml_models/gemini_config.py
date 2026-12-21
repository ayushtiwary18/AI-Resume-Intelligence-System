import os
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GEMINI_MODELS = ("gemini-3.5-flash", "gemini-3.1-flash-lite")


def load_env_file(env_path=None):
    """
    Load KEY=VALUE pairs from a local .env file into os.environ
    without overwriting existing environment variables.
    """
    target = Path(env_path) if env_path else (PROJECT_ROOT / ".env")
    if not target.is_file():
        return False

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]

        if key and key not in os.environ:
            os.environ[key] = value

    return True


def get_gemini_api_key(explicit_key=None, env_path=None):
    """Resolve a Gemini API key from explicit input, .env, or environment."""
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()

    load_env_file(env_path)
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def _is_retryable_gemini_error(error):
    """Return True for transient capacity, rate-limit, or model availability errors."""
    msg = str(error).upper()
    retryable_markers = (
        "503",
        "429",
        "404",
        "UNAVAILABLE",
        "HIGH DEMAND",
        "RESOURCE_EXHAUSTED",
        "NOT_FOUND",
        "OVERLOADED",
    )
    return any(marker in msg for marker in retryable_markers)


def _format_gemini_error(error, fallback_message):
    """Turn raw SDK/network exceptions into clean, actionable user messages."""
    msg = str(error).lower()
    if any(
        token in msg
        for token in (
            "getaddrinfo",
            "connection",
            "connecterror",
            "timeout",
            "timed out",
            "network",
            "unreachable",
            "name or service not known",
        )
    ):
        return f"No internet connection or unable to reach Gemini. Please check your connection and try again. {fallback_message}"
    if any(
        token in msg
        for token in (
            "503",
            "429",
            "unavailable",
            "high demand",
            "resource_exhausted",
            "overloaded",
        )
    ):
        return f"Gemini is currently experiencing high demand. Please try again in a moment. {fallback_message}"
    if any(
        token in msg
        for token in (
            "401",
            "403",
            "api_key_invalid",
            "api key not valid",
            "permission_denied",
        )
    ):
        return f"Your Gemini API key appears invalid or unauthorized. Please check GEMINI_API_KEY in .env. {fallback_message}"
    return f"Gemini request failed ({error}). {fallback_message}"


def generate_gemini_text(
    prompt,
    api_key=None,
    model_name=DEFAULT_GEMINI_MODEL,
    fallback_message="Showing deterministic local output.",
):
    """
    Call Gemini with a prompt and return a uniform status dictionary,
    retrying across fallback models on transient 503/429 spikes and
    falling back cleanly to deterministic output when unavailable.
    """
    resolved_key = get_gemini_api_key(api_key)

    if not resolved_key or resolved_key == "your_gemini_api_key_here":
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": f"No GEMINI_API_KEY provided. {fallback_message}",
        }

    candidate_models = list(dict.fromkeys([model_name, *FALLBACK_GEMINI_MODELS]))
    last_error = None

    try:
        from google import genai

        client = genai.Client(api_key=resolved_key)
        for idx, candidate_model in enumerate(candidate_models):
            try:
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=prompt,
                )
                text = getattr(response, "text", None)
                if text and text.strip():
                    return {
                        "source": "gemini",
                        "ai_text": text.strip(),
                        "error": None,
                    }
                last_error = RuntimeError("Gemini returned an empty response")
            except Exception as error:
                last_error = error
                if not _is_retryable_gemini_error(error) or idx == len(candidate_models) - 1:
                    break
                time.sleep(0.6)

    except ImportError:
        try:
            import google.generativeai as legacy_genai

            legacy_genai.configure(api_key=resolved_key)
            for idx, candidate_model in enumerate(candidate_models):
                try:
                    model = legacy_genai.GenerativeModel(candidate_model)
                    response = model.generate_content(prompt)
                    text = getattr(response, "text", None)
                    if text and text.strip():
                        return {
                            "source": "gemini",
                            "ai_text": text.strip(),
                            "error": None,
                        }
                    last_error = RuntimeError("Gemini returned an empty response")
                except Exception as error:
                    last_error = error
                    if not _is_retryable_gemini_error(error) or idx == len(candidate_models) - 1:
                        break
                    time.sleep(0.6)
        except ImportError:
            return {
                "source": "deterministic",
                "ai_text": None,
                "error": f"google-genai package is not installed. {fallback_message}",
            }

    return {
        "source": "deterministic",
        "ai_text": None,
        "error": _format_gemini_error(last_error, fallback_message),
    }


def init_gemini_settings(toggle_key="enable_gemini_ai"):
    """Initialize Gemini API key from .env/environment; AI features stay enabled automatically."""
    import streamlit as st

    if "gemini_api_key" not in st.session_state or not (st.session_state["gemini_api_key"] or "").strip():
        st.session_state["gemini_api_key"] = get_gemini_api_key()

    return True, st.session_state["gemini_api_key"]


def render_gemini_settings_controls(
    toggle_label=None,
    toggle_key="enable_gemini_ai",
    help_text=None,
):
    """Render compact Gemini API key controls (no manual enable toggle required)."""
    import streamlit as st

    init_gemini_settings(toggle_key=toggle_key)

    st.markdown("**AI Settings (Gemini)**")
    st.caption("AI features are enabled automatically when internet and API key are available.")
    api_key = st.text_input(
        "Gemini API Key",
        key="gemini_api_key",
        type="password",
        placeholder="AQ... or AIza...",
        help="Loaded automatically from .env when configured.",
    )
    if st.button("Test Gemini Key", key=f"test_gemini_{toggle_key}", use_container_width=True):
        check = generate_gemini_text("Reply with exactly: OK", api_key=api_key)
        if check["source"] == "gemini":
            st.success("Gemini API connected!")
        else:
            st.error(check["error"])
    st.caption(
        "Free key at [Google AI Studio](https://aistudio.google.com/apikey) "
        "or set `GEMINI_API_KEY` in `.env`."
    )
    return True, api_key


def render_gemini_sidebar(
    toggle_label=None,
    toggle_key="enable_gemini_ai",
    help_text=None,
    section_title="AI Settings",
):
    """Render compact, collapsed Gemini API key settings in the sidebar."""
    import streamlit as st

    _, current_key = init_gemini_settings(toggle_key=toggle_key)
    has_key = bool((current_key or "").strip() and current_key.strip() != "your_gemini_api_key_here")
    expander_label = (
        f"⚙️ {section_title} · Connected"
        if has_key
        else f"⚙️ {section_title} · Offline"
    )

    with st.sidebar:
        with st.expander(expander_label, expanded=False):
            return render_gemini_settings_controls(toggle_key=toggle_key)
