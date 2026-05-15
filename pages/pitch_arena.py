"""
Pitch Arena — dual AI investors debate live (Groq, no canned responses).
"""

import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from backend.utils import load_environment

load_environment()

from backend.ai_engine import (
    AGENTS,
    configure_groq,
    generate_joint_verdict,
    run_arena_opening,
    run_founder_turn,
    run_investor_debate_round,
)
from backend.auth import init_session_state, require_auth
from backend.database import save_chat_message, save_pitch
from backend.prompts import build_pitch_context
from frontend.components import (
    agent_panel_header,
    analysis_section,
    chat_container,
    investment_meter,
    verdict_badge,
)
from frontend.ui import inject_html, render_sidebar_user, setup_page

st.set_page_config(
    page_title="Pitch Arena | Founder vs AI",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()

if not require_auth():
    st.warning("Please log in from the home page to enter the Pitch Arena.")
    st.stop()

setup_page(
    title="Pitch Arena",
    tagline="Two AI investors. One founder. Live debate.",
    show_hero=True,
)
render_sidebar_user()

ok_groq, groq_err = configure_groq()
if not ok_groq:
    st.error(groq_err)
    st.stop()

st.markdown(agent_panel_header(), unsafe_allow_html=True)

CATEGORIES = [
    "SaaS", "FinTech", "HealthTech", "EdTech", "E-Commerce",
    "AI / ML", "Consumer", "B2B", "Hardware", "Other",
]


def reset_pitch_session() -> None:
    st.session_state.chat_messages = []
    st.session_state.analysis_result = None
    st.session_state.pitch_submitted = False
    st.session_state.current_pitch_id = str(uuid.uuid4())


def save_msg(msg: dict) -> None:
    save_chat_message({
        "pitch_id": st.session_state.current_pitch_id,
        "user_email": st.session_state.user_email,
        "role": msg.get("role"),
        "agent_name": msg.get("agent_name", ""),
        "content": msg.get("content", ""),
    })


def render_chat_messages() -> None:
    inject_html(chat_container(st.session_state.chat_messages))
    for msg in st.session_state.chat_messages:
        role = msg.get("role", "user")
        if role == "user":
            with st.chat_message("user", avatar="🧑‍💼"):
                st.markdown(msg["content"])
        else:
            agent = AGENTS.get(role, {})
            display_name = msg.get("agent_name", agent.get("name", "Investor"))
            with st.chat_message(display_name, avatar=agent.get("avatar", "🦈")):
                st.markdown(msg["content"])


# ---------- Startup intake ----------
st.markdown("### Startup Intake")

with st.form("startup_intake_form", clear_on_submit=False):
    c1, c2 = st.columns(2)
    with c1:
        startup_name = st.text_input("Startup Name *", placeholder="NovaPay")
        category = st.selectbox("Category *", CATEGORIES)
        target_audience = st.text_input("Target Audience *", placeholder="College students")
    with c2:
        revenue_model = st.text_input("Revenue Model *", placeholder="Freemium subscription")
        pitch = st.text_area(
            "Your Pitch *",
            height=220,
            placeholder="Problem, solution, traction, and what you need from investors...",
        )
    submitted = st.form_submit_button("Enter the Arena", use_container_width=True, type="primary")

if submitted:
    if not all([startup_name, target_audience, revenue_model, pitch]):
        st.error("Please fill in all required fields.")
    else:
        st.session_state.pitch_data = {
            "startup_name": startup_name,
            "category": category,
            "target_audience": target_audience,
            "revenue_model": revenue_model,
            "pitch": pitch,
        }
        reset_pitch_session()
        st.session_state.pitch_submitted = True
        st.session_state.startup_context = build_pitch_context(
            startup_name, category, target_audience, revenue_model, pitch
        )

        with st.spinner("Victoria and Marcus are entering the tank..."):
            try:
                opening_msgs = run_arena_opening(st.session_state.startup_context)
                st.session_state.chat_messages = opening_msgs
                for m in opening_msgs:
                    save_msg(m)
            except Exception as e:
                st.error(f"AI agents failed to start: {e}")
                st.stop()
        st.rerun()

# ---------- Live arena ----------
if st.session_state.get("pitch_submitted") and st.session_state.get("pitch_data"):
    form = st.session_state.pitch_data
    st.success(f"Pitching **{form['startup_name']}** — the investors are debating your idea.")

    render_chat_messages()

    user_input = st.chat_input("Respond to the investors...")

    if user_input:
        founder_msg = {"role": "user", "agent_name": "Founder", "content": user_input}
        st.session_state.chat_messages.append(founder_msg)
        save_msg(founder_msg)

        ctx = st.session_state.startup_context
        with st.spinner("Victoria and Marcus are responding..."):
            try:
                replies = run_founder_turn(st.session_state.chat_messages, ctx)
                for m in replies:
                    st.session_state.chat_messages.append(m)
                    save_msg(m)
            except Exception as e:
                st.error(f"Agent error: {e}")
        st.rerun()

    st.divider()
    col_a, col_b = st.columns(2)

    with col_a:
        if st.button("Investors Debate (no founder input)", use_container_width=True):
            with st.spinner("Victoria and Marcus are debating..."):
                try:
                    debate_msgs = run_investor_debate_round(
                        st.session_state.chat_messages,
                        st.session_state.startup_context,
                    )
                    for m in debate_msgs:
                        st.session_state.chat_messages.append(m)
                        save_msg(m)
                except Exception as e:
                    st.error(f"Debate error: {e}")
            st.rerun()

    with col_b:
        verdict_clicked = st.button(
            "Committee Verdict & Scores",
            type="primary",
            use_container_width=True,
        )

    if verdict_clicked:
        with st.spinner("Investment committee is deliberating..."):
            try:
                result = generate_joint_verdict(
                    st.session_state.chat_messages,
                    st.session_state.startup_context,
                )
            except Exception as e:
                st.error(f"Verdict failed: {e}")
                st.stop()

        st.session_state.analysis_result = result
        form = st.session_state.pitch_data
        save_pitch({
            "user_email": st.session_state.user_email,
            "pitch_id": st.session_state.current_pitch_id,
            "startup_name": form["startup_name"],
            "category": form["category"],
            "target_audience": form["target_audience"],
            "revenue_model": form["revenue_model"],
            "pitch": form["pitch"],
            "investment_score": result["investment_score"],
            "success_probability": result["success_probability"],
            "verdict": result["verdict"],
            "analysis": result["raw_analysis"],
            "chat_count": len(st.session_state.chat_messages),
        })
        st.rerun()

    if st.session_state.get("analysis_result"):
        result = st.session_state.analysis_result
        st.markdown("## Investment Committee Report")

        m1, m2, m3 = st.columns(3)
        m1.metric("Investment Score", f"{result['investment_score']:.0f} / 100")
        m2.metric("Success Probability", f"{result['success_probability']:.0f}%")
        m3.markdown(verdict_badge(result["verdict"]), unsafe_allow_html=True)

        st.markdown(
            investment_meter(result["investment_score"], "Investment Score"),
            unsafe_allow_html=True,
        )
        st.progress(result["investment_score"] / 100)
        st.progress(result["success_probability"] / 100, text="Success probability")

        st.markdown("---")
        st.markdown(result["raw_analysis"])

        for key, title in [
            ("victoria's_position", "Victoria's Position"),
            ("marcus's_position", "Marcus's Position"),
            ("investor_analysis", "Investor Analysis"),
            ("strengths", "Strengths"),
            ("weaknesses", "Weaknesses"),
            ("risks", "Risks"),
        ]:
            sections = result.get("sections", {})
            body = sections.get(key, "")
            if body:
                st.markdown(analysis_section(title, body), unsafe_allow_html=True)

else:
    st.info("Complete the form above and click **Enter the Arena** to start the dual-investor pitch.")
