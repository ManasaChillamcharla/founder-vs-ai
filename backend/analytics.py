"""
Analytics helpers: chart data, gauges, metrics for dashboard.
"""

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def pitches_to_dataframe(pitches: list[dict]) -> pd.DataFrame:
    """Convert pitch list to pandas DataFrame for charts."""
    if not pitches:
        return pd.DataFrame(
            columns=[
                "startup_name",
                "category",
                "investment_score",
                "success_probability",
                "verdict",
                "created_at",
            ]
        )

    rows = []
    for p in pitches:
        rows.append(
            {
                "startup_name": p.get("startup_name", "Unknown"),
                "category": p.get("category", "Other"),
                "investment_score": float(p.get("investment_score", 0)),
                "success_probability": float(p.get("success_probability", 0)),
                "verdict": p.get("verdict", "NOT INVEST"),
                "created_at": p.get("created_at", ""),
            }
        )
    return pd.DataFrame(rows)


def create_score_timeline_chart(df: pd.DataFrame) -> go.Figure:
    """Line chart of investment scores over time."""
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No pitch data yet — enter the Pitch Arena!",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=16, color="#94a3b8"),
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=320,
        )
        return fig

    df = df.copy()
    df["idx"] = range(1, len(df) + 1)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["idx"],
            y=df["investment_score"],
            mode="lines+markers",
            name="Investment Score",
            line=dict(color="#22d3ee", width=3),
            marker=dict(size=10),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["idx"],
            y=df["success_probability"],
            mode="lines+markers",
            name="Success Probability",
            line=dict(color="#a78bfa", width=3),
            marker=dict(size=10),
        )
    )
    fig.update_layout(
        title="Score Trends",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
        xaxis_title="Pitch #",
        yaxis_title="Score",
        yaxis=dict(range=[0, 100]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=320,
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return fig


def create_category_chart(df: pd.DataFrame) -> go.Figure:
    """Bar chart of pitches by category."""
    if df.empty:
        fig = go.Figure()
        fig.update_layout(template="plotly_dark", height=280)
        return fig

    counts = df.groupby("category").size().reset_index(name="count")
    fig = px.bar(
        counts,
        x="category",
        y="count",
        color="count",
        color_continuous_scale=["#0ea5e9", "#8b5cf6"],
    )
    fig.update_layout(
        title="Pitches by Category",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
        showlegend=False,
        height=280,
        coloraxis_showscale=False,
    )
    return fig


def create_verdict_pie(stats: dict[str, Any]) -> go.Figure:
    """Pie chart of INVEST vs NOT INVEST."""
    labels = ["INVEST", "NOT INVEST"]
    values = [stats.get("invest_count", 0), stats.get("pass_count", 0)]

    if sum(values) == 0:
        values = [1, 1]
        labels = ["No data", ""]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.55,
                marker=dict(colors=["#10b981", "#ef4444"]),
                textinfo="label+percent",
            )
        ]
    )
    fig.update_layout(
        title="Investment Decisions",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        height=280,
    )
    return fig


def create_gauge_chart(value: float, title: str, color: str = "#22d3ee") -> go.Figure:
    """Gauge indicator for scores."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title, "font": {"size": 14, "color": "#e2e8f0"}},
            number={"font": {"size": 28, "color": "#f8fafc"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#64748b"},
                "bar": {"color": color},
                "bgcolor": "rgba(30,41,59,0.8)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 40], "color": "rgba(239,68,68,0.3)"},
                    {"range": [40, 70], "color": "rgba(234,179,8,0.3)"},
                    {"range": [70, 100], "color": "rgba(16,185,129,0.3)"},
                ],
            },
        )
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        height=220,
        margin=dict(l=20, r=20, t=50, b=10),
    )
    return fig
