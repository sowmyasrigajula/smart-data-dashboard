from flask import Blueprint, jsonify, g
from jwt_utils import jwt_required
from models.analytics_model import (
    followers_growth_series, engagement_series, likes_vs_comments,
    post_performance, best_performing_post, platform_comparison,
    weekly_trend, daily_heatmap, top_posts, growth_summary,
)

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")


@analytics_bp.get("/analytics")
@jwt_required
def get_analytics():
    uid = g.current_user["id"]
    return jsonify({
        "followers_growth": followers_growth_series(uid),
        "engagement":       engagement_series(uid),
        "likes_vs_comments": likes_vs_comments(uid),
        "post_performance": post_performance(uid),
    })


@analytics_bp.get("/reports")
@jwt_required
def get_reports():
    uid = g.current_user["id"]
    return jsonify({
        "best_post":          best_performing_post(uid),
        "platform_comparison": platform_comparison(uid),
        "weekly_trend":       weekly_trend(uid),
        "daily_heatmap":      daily_heatmap(uid),
        "top_posts":          top_posts(uid),
        "growth_summary":     growth_summary(uid),
        "likes_vs_comments":  likes_vs_comments(uid),
        "engagement":         engagement_series(uid),
    })

