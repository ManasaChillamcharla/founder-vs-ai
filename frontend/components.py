"""
Reusable HTML/UI components for Streamlit injection.
"""

import html

AGENT_LABELS = {
    "user": ("You — Founder", "user"),
    "shark_a": ("Victoria Chen · Growth", "shark-a"),
    "shark_b": ("Marcus Hale · Skeptic", "shark-b"),
}


def score_card(value: str, label: str, color: str = "#8fa4bf") -> str:
    return f"""
    <div class="fva-score-card">
        <div class="value" style="color:{color}">{html.escape(str(value))}</div>
        <div class="label">{html.escape(label)}</div>
    </div>
    """


def score_grid(cards_html: list[str]) -> str:
    return f'<div class="fva-score-grid">{"".join(cards_html)}</div>'


def verdict_badge(verdict: str) -> str:
    v = verdict.upper()
    css = "invest" if v == "INVEST" else "pass"
    return f'<div class="fva-verdict {css}">{html.escape(v)}</div>'


def investment_meter(score: float, label: str = "Investment Score") -> str:
    pct = max(0, min(100, float(score)))
    return f"""
    <div class="fva-glass fva-meter-card">
        <div class="fva-meter-header">
            <span>{html.escape(label)}</span>
            <span class="fva-meter-value">{pct:.0f}%</span>
        </div>
        <div class="fva-meter">
            <div class="fva-meter-fill" data-target="{pct}%" style="width:{pct}%"></div>
        </div>
    </div>
    """


def chat_bubble(role: str, content: str, agent_name: str = "") -> str:
    label, css = AGENT_LABELS.get(role, (agent_name or "Investor", "shark-a"))
    if agent_name and role != "user":
        label = agent_name
    safe = html.escape(content).replace("\n", "<br>")
    return f"""
    <div class="fva-chat-bubble {css}">
        <div class="role">{html.escape(label)}</div>
        {safe}
    </div>
    """


def chat_container(messages: list[dict]) -> str:
    bubbles = [
        chat_bubble(m.get("role", "user"), m.get("content", ""), m.get("agent_name", ""))
        for m in messages
    ]
    inner = "".join(bubbles) if bubbles else (
        '<p class="fva-empty-chat">The investors are waiting for your pitch…</p>'
    )
    return f'<div class="fva-chat-container">{inner}</div>'


def agent_panel_header() -> str:
    return """
    <div class="fva-agent-row">
        <div class="fva-agent-chip victoria">📈 Victoria Chen — Growth</div>
        <span class="fva-agent-vs">VS</span>
        <div class="fva-agent-chip marcus">🔍 Marcus Hale — Skeptic</div>
    </div>
    """


def analysis_section(title: str, body: str) -> str:
    return f"""
    <div class="fva-section">
        <h4>{html.escape(title)}</h4>
        <p>{html.escape(body).replace(chr(10), "<br>")}</p>
    </div>
    """


def hero_block(title: str = "Founder vs AI", tagline: str = "") -> str:
    return f"""
    <div class="fva-hero">
        <h1>{html.escape(title)}</h1>
        <p class="tagline">{html.escape(tagline)}</p>
    </div>
    """


def api_key_banner() -> str:
    return """
    <div class="fva-glass fva-warning">
        <p>GROQ_API_KEY is missing. Add it to .env — live AI agents will not run until configured.</p>
    </div>
    """
