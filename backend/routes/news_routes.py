import os
import requests
from flask import Blueprint, jsonify, request
from jwt_utils import jwt_required

news_bp = Blueprint("news", __name__, url_prefix="/api")

NEWS_API_BASE = "https://newsapi.org/v2"


@news_bp.get("/trending")
@jwt_required
def get_trending():
    category = request.args.get("category", "technology")
    api_key = os.environ.get("NEWS_API_KEY", "")

    resp = requests.get(
        f"{NEWS_API_BASE}/top-headlines",
        params={
            "category": category,
            "language": "en",
            "pageSize": 12,
            "apiKey": api_key,
        },
        timeout=10,
    )

    if not resp.ok:
        return jsonify({"message": "Failed to fetch news"}), 502

    data = resp.json()
    articles = [
        {
            "title": a.get("title", ""),
            "source": a.get("source", {}).get("name", ""),
            "url": a.get("url", ""),
            "image": a.get("urlToImage", ""),
            "published": a.get("publishedAt", ""),
            "description": a.get("description", ""),
        }
        for a in data.get("articles", [])
        if a.get("title") and "[Removed]" not in a.get("title", "")
    ]

    return jsonify({"category": category, "articles": articles})
