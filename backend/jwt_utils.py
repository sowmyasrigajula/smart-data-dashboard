from functools import wraps

import jwt
from flask import request, jsonify, g

from config import config
from models.user_model import get_user_by_id


def _jwt_secret():
    return config.JWT_SECRET_KEY

def _jwt_algorithm():
    return config.JWT_ALGORITHM

def decode_token(token: str):
    try:
        payload = jwt.decode(
            token, _jwt_secret(), algorithms=[_jwt_algorithm()]
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def jwt_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"message": "Authorization header missing or invalid."}), 401

        token = auth_header.split(" ", 1)[1].strip()
        payload = decode_token(token)
        if not payload:
            return jsonify({"message": "Invalid or expired token."}), 401

        user_id = int(payload.get("sub"))
        user = get_user_by_id(user_id)
        if not user:
            return jsonify({"message": "User not found."}), 401

        # Save user info in Flask global context for this request
        g.current_user = user
        return f(*args, **kwargs)

    return decorated

