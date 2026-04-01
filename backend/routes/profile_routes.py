from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required
from models.db import query_one, execute
from werkzeug.security import generate_password_hash, check_password_hash

profile_bp = Blueprint("profile", __name__, url_prefix="/api")

@profile_bp.get("/profile")
@jwt_required
def get_profile():
    user = g.current_user
    return jsonify({"id": user["id"], "name": user["name"], "email": user["email"]})

@profile_bp.put("/profile")
@jwt_required
def update_profile():
    user = g.current_user
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    if not name or not email:
        return jsonify({"message": "Name and email required"}), 400
    execute("UPDATE users SET name=%s, email=%s WHERE id=%s", (name, email, user["id"]))
    _log(user["id"], f"Updated profile")
    return jsonify({"message": "Profile updated"})

@profile_bp.put("/profile/password")
@jwt_required
def change_password():
    user = g.current_user
    data = request.get_json() or {}
    current = data.get("current_password", "")
    new_pw = data.get("new_password", "")
    if not current or not new_pw:
        return jsonify({"message": "Both passwords required"}), 400
    row = query_one("SELECT password_hash FROM users WHERE id=%s", (user["id"],))
    if not check_password_hash(row["password_hash"], current):
        return jsonify({"message": "Current password incorrect"}), 401
    execute("UPDATE users SET password_hash=%s WHERE id=%s",
            (generate_password_hash(new_pw), user["id"]))
    _log(user["id"], "Changed password")
    return jsonify({"message": "Password changed"})

def _log(user_id, action):
    execute("INSERT INTO activity_log (user_id, action) VALUES (%s, %s)", (user_id, action))
