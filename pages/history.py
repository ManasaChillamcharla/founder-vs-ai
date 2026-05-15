"""
History — view previous pitches, AI responses, scores, timestamps.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from backend.utils import load_environment

load_environment()

from backend.auth import init_session_state, require_auth
from backend.database import get_pitch_chats, get_user_pitches
from frontend.components import investment_meter, verdict_badge
from frontend.ui import render_sidebar_user, setup_page

st.set_page_config(
    page_title="History | Founder vs AI",
    page_icon="📜",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
setup_page(
    title="Pitch History",
    tagline="Review past pitches, AI verdicts, and conversation logs.",
    show_hero=True,
)

if not require_auth():
    st.warning("Please log in from the home page to view history.")
    st.stop()

render_sidebar_user()

email = st.session_state.user_email
pitches = get_user_pitches(email)

if not pitches:
    st.info("No pitches yet. Head to the **Pitch Arena** to make your first pitch!")
    st.stop()

st.markdown(f"### 📂 {len(pitches)} Saved Pitch(es)")

for idx, pitch in enumerate(pitches):
    name = pitch.get("startup_name", "Untitled")
    created = pitch.get("created_at", "Unknown date")
    score = pitch.get("investment_score", 0)
    prob = pitch.get("success_probability", 0)
    verdict = pitch.get("verdict", "NOT INVEST")
    pitch_id = pitch.get("pitch_id") or pitch.get("id", str(idx))

    with st.expander(f"🚀 {name} — {verdict} ({score:.0f}/100) — {created[:10] if created else ''}"):
        c1, c2, c3 = st.columns(3)
        c1.metric("Investment Score", f"{score:.0f}")
        c2.metric("Success Probability", f"{prob:.0f}%")
        c3.markdown(verdict_badge(verdict), unsafe_allow_html=True)

        st.markdown(investment_meter(score, "Score at time of pitch"), unsafe_allow_html=True)

        st.markdown("**Category:** " + pitch.get("category", "—"))
        st.markdown("**Target Audience:** " + pitch.get("target_audience", "—"))
        st.markdown("**Revenue Model:** " + pitch.get("revenue_model", "—"))
        st.markdown("**Original Pitch:**")
        st.markdown(pitch.get("pitch", "—"))

        st.markdown("---")
        st.markdown("#### AI Investment Analysis")
        st.markdown(pitch.get("analysis", "No analysis stored."))

        # Chat log if available
        chats = get_pitch_chats(pitch_id)
        if chats:
            st.markdown("#### 💬 Conversation Log")
            from backend.ai_engine import AGENTS

            for msg in chats:
                role = msg.get("role", "user")
                if role == "user":
                    with st.chat_message("user", avatar="🧑‍💼"):
                        st.markdown(msg.get("content", ""))
                else:
                    agent = AGENTS.get(role, {})
                    display_name = msg.get("agent_name", agent.get("name", "Investor"))
                    with st.chat_message(display_name, avatar=agent.get("avatar", "🦈")):
                        st.markdown(msg.get("content", ""))
                st.caption(msg.get("timestamp", ""))
