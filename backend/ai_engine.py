"""
Groq-powered dual investor agents — live debate, no predefined responses.
"""

from typing import Any, Optional

from groq import Groq

from backend.prompts import (
    AGENT_A_NAME,
    AGENT_A_SYSTEM,
    AGENT_B_NAME,
    AGENT_B_SYSTEM,
    FULL_ANALYSIS_INSTRUCTION,
    JOINT_VERDICT_SYSTEM,
    build_pitch_context,
)
from backend.utils import (
    get_env,
    parse_investment_score,
    parse_sections,
    parse_success_probability,
    parse_verdict,
)

_client: Optional[Groq] = None
_configured: bool = False

DEFAULT_MODEL = "llama-3.3-70b-versatile"

# Agent registry
AGENTS: dict[str, dict[str, Any]] = {
    "shark_a": {
        "name": AGENT_A_NAME,
        "system": AGENT_A_SYSTEM,
        "avatar": "📈",
        "color": "#7c9cbf",
    },
    "shark_b": {
        "name": AGENT_B_NAME,
        "system": AGENT_B_SYSTEM,
        "avatar": "🔍",
        "color": "#9b8fb8",
    },
}


def configure_groq() -> tuple[bool, str]:
    """Configure Groq API client from environment."""
    global _client, _configured

    if _configured and _client is not None:
        return True, ""

    api_key = get_env("GROQ_API_KEY")
    if not api_key or api_key in ("your_key", "your_groq_key"):
        return False, "GROQ_API_KEY is not configured. Add it to your .env file."

    try:
        _client = Groq(api_key=api_key)
        _configured = True
        return True, ""
    except Exception as e:
        return False, f"Failed to configure Groq: {e}"


configure_gemini = configure_groq  # backward compatibility


def require_groq() -> Groq:
    ok, err = configure_groq()
    if not ok:
        raise RuntimeError(err)
    assert _client is not None
    return _client


def _get_model() -> str:
    return get_env("GROQ_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL


def _chat(system: str, user_prompt: str, temperature: float = 0.75, max_tokens: int = 600) -> str:
    """Single Groq completion — always live, never canned."""
    client = require_groq()
    response = client.chat.completions.create(
        model=_get_model(),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return (response.choices[0].message.content or "").strip()


def _format_transcript(messages: list[dict]) -> str:
    """Format full arena transcript for prompts."""
    lines = []
    for msg in messages:
        role = msg.get("role", "user")
        if role == "user":
            label = "Founder"
        else:
            label = msg.get("agent_name") or AGENTS.get(role, {}).get("name", "Investor")
        lines.append(f"{label}: {msg.get('content', '')}")
    return "\n".join(lines) if lines else "(No messages yet)"


def _last_message_from(agent_role: str, messages: list[dict]) -> str:
    for msg in reversed(messages):
        if msg.get("role") == agent_role:
            return msg.get("content", "")
    return ""


def generate_agent_opening(agent_id: str, startup_context: str) -> str:
    """Agent opens the pitch — unique live response."""
    agent = AGENTS[agent_id]
    prompt = f"""{startup_context}

You are {agent['name']}. The founder just entered the Pitch Arena.
Give a brief greeting and your FIRST tough question about this specific startup.
Do not copy generic investor phrases. Reference their actual pitch. Under 120 words.
"""
    return _chat(agent["system"], prompt, temperature=0.8, max_tokens=400)


def generate_agent_reply_to_founder(
    agent_id: str,
    messages: list[dict],
    startup_context: str,
) -> str:
    """Agent responds to the founder's latest message."""
    agent = AGENTS[agent_id]
    latest_founder = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            latest_founder = msg.get("content", "")
            break

    prompt = f"""{startup_context}

Conversation so far:
{_format_transcript(messages)}

Founder's latest message:
{latest_founder}

Respond as {agent['name']} only. Ask a sharp follow-up or challenge their claim.
"""
    return _chat(agent["system"], prompt, temperature=0.82, max_tokens=500)


def generate_agent_debate(
    agent_id: str,
    messages: list[dict],
    startup_context: str,
) -> str:
    """Agent debates the OTHER investor's last point."""
    agent = AGENTS[agent_id]
    other_id = "shark_b" if agent_id == "shark_a" else "shark_a"
    other_name = AGENTS[other_id]["name"]
    other_last = _last_message_from(other_id, messages)

    prompt = f"""{startup_context}

Full conversation:
{_format_transcript(messages)}

{other_name} just said:
"{other_last}"

Respond as {agent['name']}. Directly agree or disagree with {other_name} on this startup.
Bring new insight — do not repeat what you already said. Under 130 words.
"""
    return _chat(agent["system"], prompt, temperature=0.85, max_tokens=500)


def run_investor_debate_round(
    messages: list[dict],
    startup_context: str,
) -> list[dict]:
    """
    One debate round: Victoria speaks, then Marcus counters.
    Returns two new message dicts to append.
    """
    new_messages: list[dict] = []

    for agent_id in ("shark_a", "shark_b"):
        if agent_id == "shark_a":
            content = generate_agent_debate(agent_id, messages + new_messages, startup_context)
        else:
            content = generate_agent_debate(agent_id, messages + new_messages, startup_context)

        new_messages.append({
            "role": agent_id,
            "agent_name": AGENTS[agent_id]["name"],
            "content": content,
        })

    return new_messages


def run_founder_turn(
    messages: list[dict],
    startup_context: str,
) -> list[dict]:
    """
    After founder speaks: Victoria replies, Marcus debates Victoria.
    """
    new_msgs: list[dict] = []

    v_content = generate_agent_reply_to_founder("shark_a", messages, startup_context)
    new_msgs.append({
        "role": "shark_a",
        "agent_name": AGENT_A_NAME,
        "content": v_content,
    })

    m_content = generate_agent_debate("shark_b", messages + new_msgs, startup_context)
    new_msgs.append({
        "role": "shark_b",
        "agent_name": AGENT_B_NAME,
        "content": m_content,
    })

    return new_msgs


def run_arena_opening(startup_context: str) -> list[dict]:
    """Both investors open the session — live, sequential."""
    msgs: list[dict] = []

    v_open = generate_agent_opening("shark_a", startup_context)
    msgs.append({"role": "shark_a", "agent_name": AGENT_A_NAME, "content": v_open})

    prompt_b = f"""{startup_context}

{AGENT_A_NAME} just opened the pitch session with:
"{v_open}"

You are {AGENT_B_NAME}. Respond to the founder AND push back on anything you disagree with
from {AGENT_A_NAME}. Under 130 words. Be specific to this startup.
"""
    m_open = _chat(AGENT_B_SYSTEM, prompt_b, temperature=0.82, max_tokens=450)
    msgs.append({"role": "shark_b", "agent_name": AGENT_B_NAME, "content": m_open})

    return msgs


def generate_joint_verdict(
    messages: list[dict],
    startup_context: str,
) -> dict:
    """Committee verdict after full pitch + debate transcript."""
    prompt = f"""{startup_context}

Complete arena transcript (founder + both investors debating):
{_format_transcript(messages)}

{FULL_ANALYSIS_INSTRUCTION}
"""
    text = _chat(JOINT_VERDICT_SYSTEM, prompt, temperature=0.45, max_tokens=4096)

    return {
        "raw_analysis": text,
        "sections": parse_sections(text),
        "investment_score": parse_investment_score(text),
        "success_probability": parse_success_probability(text),
        "verdict": parse_verdict(text),
    }


# Legacy aliases used elsewhere — delegate to joint verdict
def generate_full_analysis(messages: list[dict], startup_context: str) -> dict:
    return generate_joint_verdict(messages, startup_context)
