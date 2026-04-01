from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, jsonify, request

from config import config
from models.user_model import (
    create_user,
    get_user_by_email,
    verify_user_credentials,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


def generate_token(user_id: int):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=3600),
    }
    token = jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)
    return token


@auth_bp.post("/register")
def register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"message": "Name, email and password are required."}), 400

    if get_user_by_email(email):
        return jsonify({"message": "User with this email already exists."}), 400

    user_id = create_user(name, email, password)
    token = generate_token(user_id)

    return jsonify(
        {
            "message": "Registration successful.",
            "token": token,
            "user": {"id": user_id, "name": name, "email": email},
        }
    ), 201


@auth_bp.post("/login")
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"message": "Email and password are required."}), 400

    user = verify_user_credentials(email, password)
    if not user:
        return jsonify({"message": "Invalid credentials."}), 401

    token = generate_token(user["id"])

    return jsonify(
        {
            "message": "Login successful.",
            "token": token,
            "user": {"id": user["id"], "name": user["name"], "email": user["email"]},
        }
    )

