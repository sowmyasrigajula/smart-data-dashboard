from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required
from models.post_model import list_posts, get_post, create_post, update_post, delete_post
from models.db import execute as db_execute

posts_bp = Blueprint("posts", __name__, url_prefix="/api")

def _log(user_id, action):
    db_execute("INSERT INTO activity_log (user_id, action) VALUES (%s,%s)", (user_id, action))


@posts_bp.get("/posts")
@jwt_required
def get_posts():
    user = g.current_user
    posts = list_posts(user["id"])
    return jsonify(posts)


@posts_bp.post("/posts")
@jwt_required
def create_post_route():
    user = g.current_user
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    platform = data.get("platform", "").strip() or "Generic"
    scheduled_at = data.get("scheduled_at")

    if not title or not content:
        return jsonify({"message": "Title and content are required."}), 400

    post_id = create_post(user["id"], title, content, platform, scheduled_at)
    _log(user["id"], f"Created post: {title}")
    post = get_post(post_id, user["id"])
    return jsonify(post), 201


@posts_bp.put("/posts/<int:post_id>")
@jwt_required
def update_post_route(post_id: int):
    user = g.current_user
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    platform = data.get("platform", "").strip() or "Generic"
    scheduled_at = data.get("scheduled_at")

    existing = get_post(post_id, user["id"])
    if not existing:
        return jsonify({"message": "Post not found."}), 404

    if not title or not content:
        return jsonify({"message": "Title and content are required."}), 400

    update_post(post_id, user["id"], title, content, platform, scheduled_at)
    _log(user["id"], f"Updated post: {title}")
    updated = get_post(post_id, user["id"])
    return jsonify(updated)


@posts_bp.delete("/posts/<int:post_id>")
@jwt_required
def delete_post_route(post_id: int):
    user = g.current_user
    existing = get_post(post_id, user["id"])
    if not existing:
        return jsonify({"message": "Post not found."}), 404

    delete_post(post_id, user["id"])
    _log(user["id"], f"Deleted post ID {post_id}")
    return jsonify({"message": "Post deleted."})

