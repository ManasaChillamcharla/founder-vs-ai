"""
MongoDB Atlas integration via pymongo.
Collections: users, pitches, chats
"""

from typing import Any, Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from backend.utils import get_env, utc_now_iso

_client: Optional[MongoClient] = None
_db: Optional[Database] = None
_demo_mode: bool = False

# In-memory fallback when MongoDB is unavailable (local demo)
_demo_store: dict[str, list[dict]] = {
    "users": [],
    "pitches": [],
    "chats": [],
}


def is_demo_mode() -> bool:
    """True when running without a live MongoDB connection."""
    return _demo_mode


def get_client() -> Optional[MongoClient]:
    """Return MongoDB client or None if connection failed."""
    global _client, _db, _demo_mode

    if _client is not None:
        return _client

    uri = get_env("MONGO_URI")
    if not uri or uri == "your_mongodb_uri":
        _demo_mode = True
        return None

    try:
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        _client.admin.command("ping")
        _db = _client[get_env("MONGO_DB_NAME", "founder_vs_ai")]
        _demo_mode = False
        return _client
    except Exception:
        _client = None
        _db = None
        _demo_mode = True
        return None


def get_db() -> Optional[Database]:
    """Return database handle."""
    get_client()
    return _db


def _collection(name: str) -> Optional[Collection]:
    db = get_db()
    if db is not None:
        return db[name]
    return None


def _demo_find(collection: str, query: dict) -> list[dict]:
    results = []
    for doc in _demo_store.get(collection, []):
        match = all(doc.get(k) == v for k, v in query.items())
        if match:
            results.append(doc.copy())
    return results


def _demo_insert(collection: str, document: dict) -> str:
    import uuid

    doc = document.copy()
    doc["_id"] = str(uuid.uuid4())
    _demo_store.setdefault(collection, []).append(doc)
    return doc["_id"]


# ---------- Users ----------

def create_user(email: str, password_hash: str, display_name: str) -> tuple[bool, str]:
    """Insert new user. Returns (success, message)."""
    email = email.lower().strip()
    existing = find_user_by_email(email)
    if existing:
        return False, "An account with this email already exists."

    user_doc = {
        "email": email,
        "password_hash": password_hash,
        "display_name": display_name,
        "created_at": utc_now_iso(),
    }

    col = _collection("users")
    if col is not None:
        try:
            col.insert_one(user_doc)
            return True, "Account created successfully."
        except Exception as e:
            return False, f"Database error: {e}"

    _demo_insert("users", user_doc)
    return True, "Account created (demo mode — configure MONGO_URI for persistence)."


def find_user_by_email(email: str) -> Optional[dict]:
    """Find user document by email."""
    email = email.lower().strip()
    col = _collection("users")
    if col is not None:
        return col.find_one({"email": email}, {"_id": 0})

    users = _demo_find("users", {"email": email})
    return users[0] if users else None


# ---------- Pitches ----------

def save_pitch(pitch_doc: dict) -> Optional[str]:
    """Save pitch record. Returns inserted id as string."""
    pitch_doc["created_at"] = pitch_doc.get("created_at") or utc_now_iso()

    col = _collection("pitches")
    if col is not None:
        result = col.insert_one(pitch_doc)
        return str(result.inserted_id)

    return _demo_insert("pitches", pitch_doc)


def get_user_pitches(user_email: str, limit: int = 50) -> list[dict]:
    """Fetch pitches for a user, newest first."""
    col = _collection("pitches")
    if col is not None:
        cursor = col.find(
            {"user_email": user_email.lower()},
            sort=[("created_at", -1)],
            limit=limit,
        )
        pitches = []
        for doc in cursor:
            doc["id"] = str(doc.pop("_id", ""))
            pitches.append(doc)
        return pitches

    pitches = _demo_find("pitches", {"user_email": user_email.lower()})
    pitches.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return pitches[:limit]


def get_pitch_by_id(pitch_id: str, user_email: str) -> Optional[dict]:
    """Fetch single pitch owned by user."""
    from bson import ObjectId

    col = _collection("pitches")
    if col is not None:
        try:
            doc = col.find_one(
                {"_id": ObjectId(pitch_id), "user_email": user_email.lower()}
            )
            if doc:
                doc["id"] = str(doc.pop("_id"))
            return doc
        except Exception:
            return None

    for doc in _demo_store.get("pitches", []):
        if doc.get("_id") == pitch_id and doc.get("user_email") == user_email.lower():
            d = doc.copy()
            d["id"] = d.pop("_id", pitch_id)
            return d
    return None


# ---------- Chats ----------

def save_chat_message(chat_doc: dict) -> Optional[str]:
    """Persist a chat message linked to a pitch session."""
    chat_doc["timestamp"] = chat_doc.get("timestamp") or utc_now_iso()

    col = _collection("chats")
    if col is not None:
        result = col.insert_one(chat_doc)
        return str(result.inserted_id)

    return _demo_insert("chats", chat_doc)


def get_pitch_chats(pitch_id: str) -> list[dict]:
    """Get all chat messages for a pitch."""
    col = _collection("chats")
    if col is not None:
        cursor = col.find({"pitch_id": pitch_id}, sort=[("timestamp", 1)])
        return list(cursor)

    return [c for c in _demo_store.get("chats", []) if c.get("pitch_id") == pitch_id]


def get_user_stats(user_email: str) -> dict[str, Any]:
    """Aggregate dashboard stats for user."""
    pitches = get_user_pitches(user_email, limit=200)
    if not pitches:
        return {
            "total_pitches": 0,
            "avg_investment_score": 0,
            "avg_success_probability": 0,
            "invest_count": 0,
            "pass_count": 0,
        }

    scores = [p.get("investment_score", 0) for p in pitches if p.get("investment_score")]
    probs = [p.get("success_probability", 0) for p in pitches if p.get("success_probability")]
    invest = sum(1 for p in pitches if p.get("verdict") == "INVEST")
    passed = sum(1 for p in pitches if p.get("verdict") == "NOT INVEST")

    return {
        "total_pitches": len(pitches),
        "avg_investment_score": round(sum(scores) / len(scores), 1) if scores else 0,
        "avg_success_probability": round(sum(probs) / len(probs), 1) if probs else 0,
        "invest_count": invest,
        "pass_count": passed,
    }
