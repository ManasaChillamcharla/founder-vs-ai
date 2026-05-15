"""
Dashboard — metrics, charts, gauges, investment probability.
"""

import sys
from pathlib import Path

# Ensure project root on path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from backend.utils import load_environment

load_environment()

from backend.analytics import (
    create_category_chart,
    create_gauge_chart,
    create_score_timeline_chart,
    create_verdict_pie,
    pitches_to_dataframe,
)
from backend.auth import init_session_state, require_auth
from backend.database import get_user_pitches, get_user_stats
from frontend.components import investment_meter, score_card, score_grid
from frontend.ui import render_sidebar_user, setup_page

st.set_page_config(
    page_title="Dashboard | Founder vs AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
setup_page(
    title="Investor Dashboard",
    tagline="Track your pitches, scores, and AI investment decisions.",
    show_hero=True,
)

if not require_auth():
    st.warning("Please log in from the home page to access the dashboard.")
    st.stop()

render_sidebar_user()

email = st.session_state.user_email
stats = get_user_stats(email)
pitches = get_user_pitches(email)
df = pitches_to_dataframe(pitches)

# ---------- Key metrics ----------
st.markdown("### 📈 Portfolio Metrics")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Pitches", stats["total_pitches"])
col2.metric("Avg Investment Score", f"{stats['avg_investment_score']:.0f}")
col3.metric("Avg Success Probability", f"{stats['avg_success_probability']:.0f}%")
col4.metric("Deals Won", stats["invest_count"])

# ---------- Score cards HTML ----------
if pitches:
    latest = pitches[0]
    cards = [
        score_card(f"{latest.get('investment_score', 0):.0f}", "Latest Score", "#22d3ee"),
        score_card(f"{latest.get('success_probability', 0):.0f}%", "Success Odds", "#a78bfa"),
        score_card(latest.get("verdict", "—"), "Latest Verdict",
                   "#10b981" if latest.get("verdict") == "INVEST" else "#f43f5e"),
        score_card(latest.get("category", "—")[:12], "Category", "#f472b6"),
    ]
    st.markdown(score_grid(cards), unsafe_allow_html=True)
    st.markdown(
        investment_meter(float(latest.get("investment_score", 0)), "Latest Investment Meter"),
        unsafe_allow_html=True,
    )

st.divider()

# ---------- Charts ----------
left, right = st.columns(2)

with left:
    st.plotly_chart(create_score_timeline_chart(df), use_container_width=True)
    st.plotly_chart(create_category_chart(df), use_container_width=True)

with right:
    st.plotly_chart(create_verdict_pie(stats), use_container_width=True)

    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(
            create_gauge_chart(stats["avg_investment_score"], "Avg Investment Score"),
            use_container_width=True,
        )
    with g2:
        st.plotly_chart(
            create_gauge_chart(stats["avg_success_probability"], "Avg Success %", "#a78bfa"),
            use_container_width=True,
        )

# ---------- Progress bars ----------
st.markdown("### 🎯 Investment Probability")
if stats["total_pitches"] > 0:
    invest_rate = (stats["invest_count"] / stats["total_pitches"]) * 100
    st.progress(invest_rate / 100, text=f"Invest rate: {invest_rate:.0f}% ({stats['invest_count']}/{stats['total_pitches']} pitches)")
else:
    st.info("Complete your first pitch in the Pitch Arena to populate analytics.")
