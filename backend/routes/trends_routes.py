import re
import requests
from flask import Blueprint, jsonify, request
from jwt_utils import jwt_required

trends_bp = Blueprint("trends", __name__, url_prefix="/api")

NEWSAPI_KEY = "c6d19a89359947fb98aed161acfc51ca"

def _fetch_google_trends():
    """Try Google Trends RSS feed with multiple geo options."""
    for geo in ["IN", "US"]:
        try:
            resp = requests.get(
                f"https://trends.google.com/trends/trendingsearches/daily/rss?geo={geo}",
                timeout=8,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept": "application/rss+xml, application/xml, text/xml, */*",
                },
            )
            if not resp.ok:
                continue
            titles  = re.findall(r"<title><!\[CDATA\[(.*?)\]\]></title>", resp.text)
            traffic = re.findall(r"<ht:approx_traffic>(.*?)</ht:approx_traffic>", resp.text)
            # skip the feed-level <title> (first match is usually the feed name)
            titles = [t for t in titles if t and "Google Trends" not in t]
            if titles:
                trends = []
                for i, title in enumerate(titles[:15]):
                    trends.append({
                        "title":   title,
                        "traffic": traffic[i] if i < len(traffic) else "N/A",
                        "geo":     geo,
                    })
                return trends
        except Exception as e:
            print(f"[trends] geo={geo} error: {e}")
    return []

def _fetch_newsapi_headlines():
    """Fallback: top headlines from NewsAPI as trending topics."""
    try:
        resp = requests.get(
            "https://newsapi.org/v2/top-headlines",
            params={"country": "in", "pageSize": 15, "apiKey": NEWSAPI_KEY},
            timeout=8,
        )
        if not resp.ok:
            return []
        articles = resp.json().get("articles", [])
        trends = []
        for a in articles:
            title = a.get("title", "")
            if not title or "[Removed]" in title:
                continue
            trends.append({
                "title":   title,
                "traffic": a.get("source", {}).get("name", "NewsAPI"),
                "geo":     "IN",
                "url":     a.get("url", ""),
            })
        return trends[:15]
    except Exception as e:
        print(f"[trends] newsapi fallback error: {e}")
        return []

@trends_bp.get("/google-trends")
@jwt_required
def get_trends():
    trends = _fetch_google_trends()
    source = "Google Trends"
    if not trends:
        trends = _fetch_newsapi_headlines()
        source = "NewsAPI Headlines"
    return jsonify({"trends": trends, "source": source})


@trends_bp.get("/news-search")
@jwt_required
def news_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"articles": []})
    try:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q":        q,
                "pageSize": 8,
                "language": "en",
                "sortBy":   "publishedAt",
                "apiKey":   NEWSAPI_KEY,
            },
            timeout=8,
        )
        data = resp.json() if resp.ok else {}
        articles = [
            {
                "title":       a.get("title", ""),
                "source":      (a.get("source") or {}).get("name", ""),
                "url":         a.get("url", ""),
                "image":       a.get("urlToImage", ""),
                "description": a.get("description", ""),
                "published":   a.get("publishedAt", "")[:10],
            }
            for a in data.get("articles", [])
            if a.get("title") and "[Removed]" not in a.get("title", "")
        ][:8]
        return jsonify({"articles": articles})
    except Exception as e:
        return jsonify({"error": str(e), "articles": []}), 500
