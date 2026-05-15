"""
Authentication: signup, login, bcrypt hashing, session management.
"""

import re
from typing import Optional

import bcrypt
import streamlit as st

from backend.database import create_user, find_user_by_email, is_demo_mode

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def hash_password(password: str) -> str:
    """Hash password with bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify plain password against bcrypt hash."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except Exception:
        return False


def validate_email(email: str) -> tuple[bool, str]:
    """Validate email format."""
    email = email.strip().lower()
    if not email:
        return False, "Email is required."
    if not EMAIL_PATTERN.match(email):
        return False, "Please enter a valid email address."
    return True, ""


def validate_password(password: str, confirm: str = "") -> tuple[bool, str]:
    """Validate password strength and confirmation."""
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if confirm and password != confirm:
        return False, "Passwords do not match."
    return True, ""


def init_session_state() -> None:
    """Initialize auth-related session state keys."""
    defaults = {
        "authenticated": False,
        "user_email": "",
        "user_name": "",
        "current_pitch_id": None,
        "pitch_data": {},
        "chat_messages": [],
        "analysis_result": None,
        "pitch_submitted": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def login_user(email: str, password: str) -> tuple[bool, str]:
    """Authenticate user and set session."""
    ok, msg = validate_email(email)
    if not ok:
        return False, msg

    user = find_user_by_email(email)
    if not user:
        return False, "Invalid email or password."

    if not verify_password(password, user.get("password_hash", "")):
        return False, "Invalid email or password."

    st.session_state.authenticated = True
    st.session_state.user_email = user["email"]
    st.session_state.user_name = user.get("display_name", email.split("@")[0])
    return True, f"Welcome back, {st.session_state.user_name}!"


def signup_user(email: str, password: str, display_name: str) -> tuple[bool, str]:
    """Register new user."""
    ok, msg = validate_email(email)
    if not ok:
        return False, msg

    ok, msg = validate_password(password)
    if not ok:
        return False, msg

    if not display_name.strip():
        return False, "Display name is required."

    password_hash = hash_password(password)
    success, message = create_user(email, password_hash, display_name.strip())

    if success:
        return login_user(email, password)

    return False, message


def logout_user() -> None:
    """Clear session and reset pitch state."""
    keys_to_clear = [
        "authenticated",
        "user_email",
        "user_name",
        "current_pitch_id",
        "pitch_data",
        "chat_messages",
        "analysis_result",
        "pitch_submitted",
    ]
    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]
    init_session_state()


def require_auth() -> bool:
    """
    Gate pages behind authentication.
    Returns True if user is authenticated.
    """
    init_session_state()
    return bool(st.session_state.get("authenticated"))


def get_current_user() -> Optional[dict]:
    """Return current user info from session."""
    if not st.session_state.get("authenticated"):
        return None
    return {
        "email": st.session_state.user_email,
        "name": st.session_state.user_name,
        "demo_mode": is_demo_mode(),
    }
