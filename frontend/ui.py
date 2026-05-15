"""
Frontend UI helpers: load assets, inject CSS/JS, page layout.
"""

import base64
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from backend.database import is_demo_mode
from frontend.components import api_key_banner, hero_block

FRONTEND_DIR = Path(__file__).resolve().parent


def load_css() -> None:
    """Inject custom stylesheet into Streamlit app."""
    css_path = FRONTEND_DIR / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def load_js() -> None:
    """Inject custom JavaScript animations."""
    js_path = FRONTEND_DIR / "animations.js"
    if js_path.exists():
        js = js_path.read_text(encoding="utf-8")
        components.html(f"<script>{js}</script>", height=0)


def get_logo_base64() -> str:
    """Return base64-encoded logo for embedding in HTML."""
    logo_path = FRONTEND_DIR / "assets" / "logo.png"
    if logo_path.exists():
        return base64.b64encode(logo_path.read_bytes()).decode()
    return ""


def render_logo(width: int = 120) -> None:
    """Display logo in sidebar or header."""
    logo_b64 = get_logo_base64()
    if logo_b64:
        st.sidebar.markdown(
            f'<img src="data:image/png;base64,{logo_b64}" width="{width}" '
            f'style="display:block;margin:0 auto 1rem;" alt="Founder vs AI"/>',
            unsafe_allow_html=True,
        )


def setup_page(
    title: str = "Founder vs AI",
    tagline: str = "Pitch your startup. Face the AI investor.",
    show_hero: bool = True,
) -> None:
    """
    Standard page setup: CSS, JS, optional hero, demo banner.
    Call once per page (app.py handles set_page_config).
    """
    load_css()
    load_js()

    if show_hero:
        st.markdown(hero_block(title, tagline), unsafe_allow_html=True)

    from backend.ai_engine import configure_groq

    ok, _ = configure_groq()
    if not ok:
        st.markdown(api_key_banner(), unsafe_allow_html=True)
    elif is_demo_mode():
        st.sidebar.caption("MongoDB offline — pitches saved in session only.")


def render_sidebar_user() -> None:
    """Sidebar user info and logout."""
    from backend.auth import get_current_user, logout_user

    user = get_current_user()
    if not user:
        return

    render_logo(100)
    st.sidebar.markdown("### 🦈 Investor Panel")
    st.sidebar.markdown(f"**{user['name']}**")
    st.sidebar.caption(user["email"])

    if user.get("demo_mode"):
        st.sidebar.warning("Demo / offline DB mode")

    st.sidebar.divider()

    if st.sidebar.button("Logout", use_container_width=True, type="secondary"):
        logout_user()
        st.switch_page("app.py")
        st.rerun()


def inject_html(html_content: str, height: int = 0) -> None:
    """Render raw HTML block."""
    st.markdown(html_content, unsafe_allow_html=True)
    if height > 0:
        components.html(html_content, height=height, scrolling=True)
