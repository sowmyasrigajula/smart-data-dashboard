from flask import Blueprint, jsonify, g

from jwt_utils import jwt_required
from models.analytics_model import get_dashboard_summary

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.get("/dashboard")
@jwt_required
def dashboard():
    user = g.current_user
    summary = get_dashboard_summary(user["id"]) or {}

    return jsonify(
        {
            "user": {"id": user["id"], "name": user["name"]},
            "metrics": {
                "total_followers": summary.get("total_followers", 0),
                "total_likes": summary.get("total_likes", 0),
                "total_comments": summary.get("total_comments", 0),
                "total_shares": summary.get("total_shares", 0),
                "engagement_rate": float(summary.get("engagement_rate", 0.0)),
            },
        }
    )

