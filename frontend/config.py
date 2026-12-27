
import os

_API_BASE_URL = os.getenv("NOVELNEXUS_API_URL")


def _from_streamlit_secrets() -> str | None:
    """Read NOVELNEXUS_API_URL from Streamlit secrets when available.

    Streamlit Community Cloud exposes secrets via ``st.secrets`` (and, on some
    deployments, as environment variables). ``os.getenv`` is checked first so
    explicit environment variables always win; this fallback keeps the app
    working when secrets are only surfaced through ``st.secrets``.
    """
    try:
        import streamlit as st

        return st.secrets.get("NOVELNEXUS_API_URL")  # type: ignore[attr-defined]
    except Exception:
        return None


_API_URL = _API_BASE_URL or _from_streamlit_secrets() or "http://127.0.0.1:8000"
API_BASE_URL = _API_URL
