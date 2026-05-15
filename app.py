"""
Founder vs AI — Main Streamlit entry point.
Run: streamlit run app.py
"""

import sys
from pathlib import Path

# Project root on Python path for backend/frontend imports
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from backend.utils import load_environment

load_environment()

from backend.auth import (
    init_session_state,
    login_user,
    logout_user,
    require_auth,
    signup_user,
)
from backend.database import is_demo_mode
from frontend.ui import load_css, load_js, render_logo, setup_page

# ---------- Page configuration (main entry only) ----------
st.set_page_config(
    page_title="Founder vs AI",
    page_icon="🦈",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
load_css()
load_js()

# ---------- Authenticated: landing hub ----------
if require_auth():
    setup_page(
        title="Founder vs AI",
        tagline="You are the founder. Two AI investors debate your startup live.",
        show_hero=True,
    )

    render_logo(140)

    st.markdown(
        """
        <div class="fva-glass" style="text-align:center;padding:2rem;">
            <h2 style="color:#e2e8f0;font-family:Orbitron,sans-serif;">Welcome back, founder.</h2>
            <p style="color:#94a3b8;">Use the sidebar to navigate — pitch, analyze, and track your startups.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.page_link("pages/pitch_arena.py", label="🎤 Pitch Arena", use_container_width=True)
        st.caption("Present your startup and chat with the AI investor.")
    with col2:
        st.page_link("pages/dashboard.py", label="📊 Dashboard", use_container_width=True)
        st.caption("Charts, gauges, and portfolio metrics.")
    with col3:
        st.page_link("pages/history.py", label="📜 History", use_container_width=True)
        st.caption("Review past pitches and AI verdicts.")

    if is_demo_mode():
        st.warning(
            "Running in demo mode. Add **GROQ_API_KEY** and **MONGO_URI** to `.env` "
            "or Streamlit Cloud secrets for production."
        )

    st.sidebar.markdown("### Navigation")
    st.sidebar.page_link("pages/pitch_arena.py", label="🎤 Pitch Arena")
    st.sidebar.page_link("pages/dashboard.py", label="📊 Dashboard")
    st.sidebar.page_link("pages/history.py", label="📜 History")

    if st.sidebar.button("Logout", use_container_width=True):
        logout_user()
        st.rerun()

    st.stop()

# ---------- Guest: login / signup ----------
setup_page(
    title="Founder vs AI",
    tagline="AI Shark Tank for entrepreneurs. Sign in to pitch.",
    show_hero=True,
)

st.markdown(
    '<p style="text-align:center;color:#64748b;margin-bottom:2rem;">'
    "Create an account or sign in to access the Pitch Arena.</p>",
    unsafe_allow_html=True,
)

tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

with tab_login:
    with st.form("login_form"):
        st.markdown('<div class="fva-auth-card">', unsafe_allow_html=True)
        email = st.text_input("Email", placeholder="founder@startup.com")
        password = st.text_input("Password", type="password")
        login_btn = st.form_submit_button("Login", use_container_width=True, type="primary")

        if login_btn:
            success, message = login_user(email, password)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

with tab_signup:
    with st.form("signup_form"):
        display_name = st.text_input("Display Name", placeholder="Alex Founder")
        email_s = st.text_input("Email", key="signup_email", placeholder="founder@startup.com")
        password_s = st.text_input("Password", type="password", key="signup_pass")
        confirm = st.text_input("Confirm Password", type="password")
        signup_btn = st.form_submit_button("Create Account", use_container_width=True, type="primary")

        if signup_btn:
            success, message = signup_user(email_s, password_s, display_name)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

st.markdown("---")
st.caption("© Founder vs AI — Deploy with `streamlit run app.py`")
