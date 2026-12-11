"""Authentication: password hashing, login, role guards, session helpers.

Passwords are hashed with PBKDF2-HMAC-SHA256 and a per-user random salt.
"""
import hashlib
import hmac
import secrets

from nicegui import app, ui

import database as db

ITERATIONS = 200_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode(), ITERATIONS)
    return f"pbkdf2${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode(), int(iters))
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, AttributeError):
        return False


def authenticate(username: str, password: str):
    """Return a session dict for a valid super admin or gym owner, else None."""
    username = (username or "").strip()
    if not username or not password:
        return None
    admin = db.get_super_admin_by_username(username)
    if admin and verify_password(password, admin["password_hash"]):
        return {"id": admin["id"], "username": admin["username"], "role": "super_admin", "gym_id": None}
    gym_user = db.get_gym_user_by_username(username)
    if gym_user and verify_password(password, gym_user["password_hash"]):
        return {"id": gym_user["id"], "username": gym_user["username"],
                "role": "gym_owner", "gym_id": gym_user["gym_id"]}
    return None


def current_user():
    return app.storage.user.get("session")


def login_session(session: dict, impersonated: bool = False):
    session = dict(session, impersonated=impersonated)
    app.storage.user["session"] = session


def logout_session():
    app.storage.user["session"] = None


def require_role(role: str):
    """Return the session for the required role, else redirect to login."""
    user = current_user()
    if not user or user["role"] != role:
        ui.navigate.to("/login")
        return None
    if role == "gym_owner":
        gym = db.get_gym(user["gym_id"])
        if not gym or db.gym_subscription_state(gym) in ("Suspended", "Expired"):
            ui.navigate.to("/locked")
            return None
    return user