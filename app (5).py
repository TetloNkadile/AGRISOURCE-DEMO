"""AgriSource stakeholder demonstration (Streamlit wrapper around the HTML prototype).

Run locally:   streamlit run app.py
Deploy:        Streamlit Community Cloud / any host that can run Streamlit.

Layout:
    app.py                    this file
    agrisource_demo.html      the prototype (any AgriSource*.html next to app.py also works)
    requirements.txt
    .streamlit/config.toml

Access control (optional): set AGRISOURCE_ACCESS_PASSWORD in Streamlit secrets or as an
environment variable. Prefer private app invitations as well.

This is a presentation wrapper only. It is NOT a production multi-user backend: demo
accounts, orders and payments live in the visitor's browser and are simulated.
"""

from __future__ import annotations

import hmac
import os
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

APP_DIR = Path(__file__).resolve().parent
PREFERRED_NAME = "agrisource_demo.html"
MAX_ATTEMPTS = 5          # wrong passwords allowed per session
LOCKOUT_SECONDS = 60      # cool-down once the limit is reached

st.set_page_config(
    page_title="AgriSource | Agricultural Commerce & Fulfilment",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={"About": "AgriSource stakeholder demonstration by Agroproducts and Technologies."},
)


# --------------------------------------------------------------------------- locating the prototype
def find_html_file() -> Path | None:
    """Return the prototype: explicit env override, preferred name, else newest AgriSource*.html."""
    override = os.environ.get("AGRISOURCE_HTML", "").strip()
    if override:
        path = (APP_DIR / override).resolve()
        if path.is_file():
            return path
    preferred = APP_DIR / PREFERRED_NAME
    if preferred.is_file():
        return preferred
    candidates = list(APP_DIR.glob("AgriSource*.html")) or list(APP_DIR.glob("*.html"))
    return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None


@st.cache_data(show_spinner=False)
def read_html(path: str, modified: float) -> str:
    """Read once per file version; `modified` busts the cache when the file changes."""
    return Path(path).read_text(encoding="utf-8")


# --------------------------------------------------------------------------- optional access gate
def get_gate_password() -> str:
    """Read the secret on the server; no password is shipped with the demo."""
    try:
        secret = st.secrets.get("AGRISOURCE_ACCESS_PASSWORD", "")
    except Exception:  # no secrets file, malformed file, etc.
        secret = ""
    return str(secret or os.environ.get("AGRISOURCE_ACCESS_PASSWORD", "")).strip()


def require_optional_access_password() -> None:
    expected = get_gate_password()
    if not expected or st.session_state.get("agrisource_access_ok"):
        return

    locked_until = st.session_state.get("agrisource_locked_until", 0.0)
    remaining = int(locked_until - time.time())

    _, centre, _ = st.columns([1, 2, 1])
    with centre:
        st.markdown("### 🌾 AgriSource — Stakeholder Demo")
        st.caption("Private preview by Agroproducts and Technologies")
        if remaining > 0:
            st.warning(f"Too many attempts. Please try again in {remaining} seconds.")
            st.stop()
        st.write("Enter the access password supplied with your invitation.")
        with st.form("agrisource_access_form", clear_on_submit=True):
            supplied = st.text_input("Access password", type="password")
            entered = st.form_submit_button("Open demo", use_container_width=True)
        if entered:
            # Compare bytes so non-ASCII input cannot raise an error.
            if hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
                st.session_state["agrisource_access_ok"] = True
                st.session_state.pop("agrisource_failures", None)
                st.rerun()
            failures = st.session_state.get("agrisource_failures", 0) + 1
            st.session_state["agrisource_failures"] = failures
            if failures >= MAX_ATTEMPTS:
                st.session_state["agrisource_locked_until"] = time.time() + LOCKOUT_SECONDS
                st.session_state["agrisource_failures"] = 0
                st.rerun()
            st.error(f"That access password was not recognised. ({MAX_ATTEMPTS - failures} attempts left)")
    st.stop()


require_optional_access_password()

# --------------------------------------------------------------------------- full-viewport layout
# The prototype has its own scrolling panels, so the Streamlit page itself must not scroll.
# Selectors cover current and older Streamlit versions.
st.markdown(
    """
    <style>
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        background: #f5f7f2; height: 100dvh; overflow: hidden !important;
    }
    [data-testid="stMain"], [data-testid="stMainBlockContainer"],
    [data-testid="stAppViewBlockContainer"], .main .block-container, .block-container {
        padding: 0 !important; margin: 0 !important; max-width: 100% !important;
        height: 100dvh !important; overflow: hidden !important;
    }
    [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
    [data-testid="stStatusWidget"], #MainMenu, footer { display: none !important; height: 0 !important; }
    [data-testid="stVerticalBlock"] { gap: 0 !important; }
    [data-testid="stElementContainer"], .element-container { margin: 0 !important; }
    iframe {
        border: 0 !important; display: block; width: 100% !important;
        height: 100dvh !important; min-height: 100dvh !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------- render
html_path = find_html_file()
if html_path is None:
    st.error(
        f"AgriSource interface not found. Put **{PREFERRED_NAME}** (or any AgriSource*.html file) "
        "in the same folder as app.py."
    )
    st.stop()

# components.html serves the page as an iframe whose sandbox allows scripts, forms, modals,
# downloads and same-origin storage, which the prototype's sign-in, checkout and CSV export need.
components.html(
    read_html(str(html_path), html_path.stat().st_mtime),
    height=900,  # overridden to the full viewport height by the CSS above
    scrolling=False,
)
