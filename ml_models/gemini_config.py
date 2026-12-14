import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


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


def generate_gemini_text(
    prompt,
    api_key=None,
    model_name=DEFAULT_GEMINI_MODEL,
    fallback_message="Showing deterministic local output.",
):
    """
    Call Gemini with a prompt and return a uniform status dictionary,
    falling back cleanly when no API key is configured or on failure.
    """
    resolved_key = get_gemini_api_key(api_key)

    if not resolved_key or resolved_key == "your_gemini_api_key_here":
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": f"No GEMINI_API_KEY provided. {fallback_message}",
        }

    try:
        from google import genai

        client = genai.Client(api_key=resolved_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        text = getattr(response, "text", None)

    except ImportError:
        try:
            import google.generativeai as legacy_genai

            legacy_genai.configure(api_key=resolved_key)
            model = legacy_genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = getattr(response, "text", None)
        except ImportError:
            return {
                "source": "deterministic",
                "ai_text": None,
                "error": f"google-genai package is not installed. {fallback_message}",
            }
        except Exception as error:
            return {
                "source": "deterministic",
                "ai_text": None,
                "error": f"Gemini request failed ({error}). {fallback_message}",
            }

    except Exception as error:
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": f"Gemini request failed ({error}). {fallback_message}",
        }

    if not text or not text.strip():
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": f"Gemini returned an empty response. {fallback_message}",
        }

    return {
        "source": "gemini",
        "ai_text": text.strip(),
        "error": None,
    }


def render_gemini_sidebar(
    toggle_label,
    toggle_key,
    help_text,
    section_title="Gemini AI Assistance",
):
    """
    Render shared Gemini API key settings and connection check in the Streamlit
    sidebar, keeping the key synced across multipage navigation.
    """
    import streamlit as st

    if "gemini_api_key" not in st.session_state:
        st.session_state["gemini_api_key"] = get_gemini_api_key()

    with st.sidebar:
        st.subheader(section_title)

        enabled = st.checkbox(
            toggle_label,
            value=bool(st.session_state["gemini_api_key"]),
            key=toggle_key,
            help=help_text,
        )

        api_key = st.text_input(
            "Gemini API Key",
            key="gemini_api_key",
            type="password",
            placeholder="AQ... or AIza...",
            help="Stored only for this session unless saved in a local .env file.",
        )

        if api_key.strip() and api_key.strip() != "your_gemini_api_key_here":
            st.caption("Status: API key configured.")
        else:
            st.caption("Status: Offline deterministic mode (no API key).")

        if st.button("Test Gemini Key", key=f"test_gemini_{toggle_key}"):
            check = generate_gemini_text(
                "Reply with exactly: OK",
                api_key=api_key,
            )
            if check["source"] == "gemini":
                st.success("Gemini API connected successfully!")
            else:
                st.error(check["error"])

        with st.expander("How to get a free Gemini API key"):
            st.markdown(
                "1. Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in with Google.\n"
                "2. Click **Create API key** and copy it.\n"
                "3. Either paste it above, or copy `.env.example` to `.env` in the project root and set:\n"
                "   `GEMINI_API_KEY=your_key_here`"
            )

    return enabled, api_key
