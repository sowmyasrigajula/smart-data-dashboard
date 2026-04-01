from flask import Blueprint, jsonify, request, g

from jwt_utils import jwt_required
from models.comment_model import (
    list_comments,
    create_comment,
    delete_comment,
)

comments_bp = Blueprint("comments", __name__, url_prefix="/api")


@comments_bp.get("/comments")
@jwt_required
def get_comments():
    user = g.current_user
    comments = list_comments(user["id"])
    return jsonify(comments)


@comments_bp.post("/comments")
@jwt_required
def create_comment_route():
    user = g.current_user
    data = request.get_json() or {}
    post_id = data.get("post_id")
    username = data.get("username", "").strip() or "Anonymous"
    comment_text = data.get("comment_text", "").strip()
    platform = data.get("platform", "").strip() or "Generic"
    parent_comment_id = data.get("parent_comment_id")

    if not comment_text:
        return jsonify({"message": "Comment text is required."}), 400

    comment_id = create_comment(
        user["id"], post_id, username, comment_text, platform, parent_comment_id
    )
    return jsonify(
        {
            "id": comment_id,
            "user_id": user["id"],
            "post_id": post_id,
            "username": username,
            "comment_text": comment_text,
            "platform": platform,
            "parent_comment_id": parent_comment_id,
        }
    ), 201


@comments_bp.delete("/comments/<int:comment_id>")
@jwt_required
def delete_comment_route(comment_id: int):
    user = g.current_user
    delete_comment(comment_id, user["id"])
    return jsonify({"message": "Comment deleted."})

