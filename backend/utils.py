"""
Shared utility functions for Founder vs AI.
"""

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

# Project root (founder_vs_ai/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

ENV_PLACEHOLDERS = frozenset({
    "your_key",
    "your_groq_key",
    "your_mongodb_uri",
    "your_gemini_api_key",
})


_env_loaded = False


def _parse_env_file(path: Path) -> dict[str, str]:
    """Manual .env parser fallback (handles OneDrive / encoding edge cases)."""
    if not path.is_file() or path.stat().st_size == 0:
        return {}
    out: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        out[key.strip()] = val.strip().strip('"').strip("'")
    return out


def load_environment() -> None:
    """
    Load .env from founder_vs_ai/ then parent shark tank/.
    Parent values override local placeholders when both exist on disk.
    """
    global _env_loaded
    if _env_loaded:
        return

    paths = [PROJECT_ROOT / ".env", PROJECT_ROOT.parent / ".env"]
    for env_path in paths:
        load_dotenv(env_path, override=True)
        for key, val in _parse_env_file(env_path).items():
            if val and val not in ENV_PLACEHOLDERS:
                os.environ[key] = val

    _env_loaded = True


def get_env(key: str, default: str = "") -> str:
    """Read from os.environ or Streamlit Cloud secrets (ignores placeholder values)."""
    load_environment()

    value = os.getenv(key, "").strip()
    if value and value not in ENV_PLACEHOLDERS:
        return value

    try:
        import streamlit as st

        if hasattr(st, "secrets") and key in st.secrets:
            secret_val = str(st.secrets[key]).strip()
            if secret_val and secret_val not in ENV_PLACEHOLDERS:
                return secret_val
    except Exception:
        pass

    return default.strip()


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """ISO format timestamp for MongoDB / display."""
    return utc_now().isoformat()


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp numeric value to range."""
    return max(low, min(high, value))


def extract_score(text: str, patterns: list[str]) -> Optional[float]:
    """
    Extract numeric score from AI response text using regex patterns.
    Returns first match found or None.
    """
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            try:
                return float(match.group(1))
            except (ValueError, IndexError):
                continue
    return None


def parse_investment_score(text: str) -> float:
    """Parse investment score (0-100) from analysis text."""
    patterns = [
        r"Investment Score[:\s\*]*(\d+(?:\.\d+)?)\s*/\s*100",
        r"Investment Score[:\s\*]*(\d+(?:\.\d+)?)",
        r"score[:\s]+(\d+(?:\.\d+)?)\s*/\s*100",
    ]
    score = extract_score(text, patterns)
    return clamp(score if score is not None else 50.0)


def parse_success_probability(text: str) -> float:
    """Parse success probability (0-100) from analysis text."""
    patterns = [
        r"Success Probability[:\s\*]*(\d+(?:\.\d+)?)\s*%",
        r"Success Probability[:\s\*]*(\d+(?:\.\d+)?)",
        r"probability[:\s]+(\d+(?:\.\d+)?)\s*%",
    ]
    score = extract_score(text, patterns)
    return clamp(score if score is not None else 50.0)


def parse_verdict(text: str) -> str:
    """Determine INVEST vs NOT INVEST from AI response."""
    upper = text.upper()
    if re.search(r"NOT\s+INVEST|DO\s+NOT\s+INVEST", upper):
        return "NOT INVEST"
    if re.search(r"\bINVEST\b", upper):
        return "INVEST"
    return "NOT INVEST"


def parse_sections(text: str) -> dict[str, str]:
    """
    Parse markdown ## headers into section dict.
    """
    sections: dict[str, str] = {}
    current_key = "overview"
    current_lines: list[str] = []

    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("##"):
            if current_lines:
                sections[current_key] = "\n".join(current_lines).strip()
            current_key = stripped.lstrip("#").strip().lower().replace(" ", "_")
            current_lines = []
        elif re.match(r"^\d+\.\s+", stripped):
            if current_lines:
                sections[current_key] = "\n".join(current_lines).strip()
            current_key = re.sub(r"^\d+\.\s+", "", stripped).lower().replace(" ", "_")
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections[current_key] = "\n".join(current_lines).strip()

    if not sections:
        sections["full_response"] = text.strip()

    return sections


def safe_str(value: Any, default: str = "") -> str:
    """Coerce value to string safely."""
    if value is None:
        return default
    return str(value)
