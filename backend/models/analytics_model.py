from models.db import query_one, query_all
from decimal import Decimal


def _f(v):
    return float(v) if isinstance(v, Decimal) else v


def get_dashboard_summary(user_id: int):
    sql = """
    SELECT
        COALESCE(SUM(a.followers), 0)          AS total_followers,
        COALESCE(SUM(a.likes), 0)              AS total_likes,
        COALESCE(SUM(a.comments), 0)           AS total_comments,
        COALESCE(SUM(a.shares), 0)             AS total_shares,
        COALESCE(AVG(a.engagement_rate), 0.0)  AS engagement_rate
    FROM analytics a
    WHERE a.user_id = %s
    """
    return query_one(sql, (user_id,))


def followers_growth_series(user_id: int):
    sql = """
    SELECT DATE_FORMAT(date,'%Y-%m-%d') as date, SUM(followers) as followers
    FROM analytics WHERE user_id = %s
    GROUP BY date ORDER BY date ASC
    """
    return query_all(sql, (user_id,))


def engagement_series(user_id: int):
    sql = """
    SELECT DATE_FORMAT(date,'%Y-%m-%d') as date,
           ROUND(AVG(engagement_rate),3) as engagement_rate
    FROM analytics WHERE user_id = %s
    GROUP BY date ORDER BY date ASC
    """
    return [{"date": r["date"], "engagement_rate": _f(r["engagement_rate"])} for r in query_all(sql, (user_id,))]


def likes_vs_comments(user_id: int):
    sql = """
    SELECT DATE_FORMAT(date,'%Y-%m-%d') as date,
           SUM(likes) as likes, SUM(comments) as comments
    FROM analytics WHERE user_id = %s
    GROUP BY date ORDER BY date ASC
    """
    return query_all(sql, (user_id,))


def post_performance(user_id: int):
    sql = """
    SELECT p.id, p.title, p.platform,
        COALESCE(SUM(a.likes), 0)    AS likes,
        COALESCE(SUM(a.comments), 0) AS comments,
        COALESCE(SUM(a.shares), 0)   AS shares,
        (COALESCE(SUM(a.likes),0)+COALESCE(SUM(a.comments),0)+COALESCE(SUM(a.shares),0)) AS total
    FROM posts p LEFT JOIN analytics a ON a.post_id = p.id
    WHERE p.user_id = %s
    GROUP BY p.id, p.title, p.platform ORDER BY total DESC
    """
    return query_all(sql, (user_id,))


def best_performing_post(user_id: int):
    sql = """
    SELECT p.id, p.title, p.platform,
        COALESCE(SUM(a.likes), 0)    AS likes,
        COALESCE(SUM(a.comments), 0) AS comments,
        COALESCE(SUM(a.shares), 0)   AS shares,
        (COALESCE(SUM(a.likes),0)+COALESCE(SUM(a.comments),0)+COALESCE(SUM(a.shares),0)) AS total
    FROM posts p LEFT JOIN analytics a ON a.post_id = p.id
    WHERE p.user_id = %s
    GROUP BY p.id, p.title, p.platform ORDER BY total DESC LIMIT 1
    """
    return query_one(sql, (user_id,))


def platform_comparison(user_id: int):
    sql = """
    SELECT platform,
        COALESCE(SUM(likes), 0)    AS likes,
        COALESCE(SUM(comments), 0) AS comments,
        COALESCE(SUM(shares), 0)   AS shares,
        COALESCE(MAX(followers), 0) AS peak_followers,
        COALESCE(ROUND(AVG(engagement_rate),3), 0) AS avg_engagement
    FROM analytics WHERE user_id = %s GROUP BY platform
    """
    return [
        {**r, "avg_engagement": _f(r["avg_engagement"])}
        for r in query_all(sql, (user_id,))
    ]


def weekly_trend(user_id: int):
    """Likes + comments + shares grouped by week for last 8 weeks."""
    sql = """
    SELECT DATE_FORMAT(date,'%Y-%u') as week,
           MIN(DATE_FORMAT(date,'%d %b')) as week_label,
           SUM(likes) as likes, SUM(comments) as comments,
           SUM(shares) as shares,
           ROUND(AVG(engagement_rate),3) as engagement_rate
    FROM analytics WHERE user_id=%s
    GROUP BY week ORDER BY week ASC LIMIT 8
    """
    return [
        {**r, "engagement_rate": _f(r["engagement_rate"])}
        for r in query_all(sql, (user_id,))
    ]


def daily_heatmap(user_id: int):
    """Total interactions per day of week (0=Mon..6=Sun)."""
    sql = """
    SELECT WEEKDAY(date) as dow,
           SUM(likes+comments+shares) as total
    FROM analytics WHERE user_id=%s GROUP BY dow ORDER BY dow
    """
    return query_all(sql, (user_id,))


def top_posts(user_id: int, limit: int = 5):
    sql = """
    SELECT p.id, p.title, p.platform,
        COALESCE(SUM(a.likes),0) AS likes,
        COALESCE(SUM(a.comments),0) AS comments,
        COALESCE(SUM(a.shares),0) AS shares,
        (COALESCE(SUM(a.likes),0)+COALESCE(SUM(a.comments),0)+COALESCE(SUM(a.shares),0)) AS total,
        ROUND(COALESCE(AVG(a.engagement_rate),0),3) AS avg_eng
    FROM posts p LEFT JOIN analytics a ON a.post_id=p.id
    WHERE p.user_id=%s
    GROUP BY p.id, p.title, p.platform ORDER BY total DESC LIMIT %s
    """
    return [
        {**r, "avg_eng": _f(r["avg_eng"])}
        for r in query_all(sql, (user_id, limit))
    ]


def growth_summary(user_id: int):
    """Compare this month vs last month."""
    sql = """
    SELECT
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(NOW(),'%Y-%m') THEN likes ELSE 0 END) AS this_likes,
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(DATE_SUB(NOW(),INTERVAL 1 MONTH),'%Y-%m') THEN likes ELSE 0 END) AS last_likes,
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(NOW(),'%Y-%m') THEN comments ELSE 0 END) AS this_comments,
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(DATE_SUB(NOW(),INTERVAL 1 MONTH),'%Y-%m') THEN comments ELSE 0 END) AS last_comments,
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(NOW(),'%Y-%m') THEN shares ELSE 0 END) AS this_shares,
        SUM(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(DATE_SUB(NOW(),INTERVAL 1 MONTH),'%Y-%m') THEN shares ELSE 0 END) AS last_shares,
        MAX(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(NOW(),'%Y-%m') THEN followers ELSE 0 END) AS this_followers,
        MAX(CASE WHEN DATE_FORMAT(date,'%Y-%m')=DATE_FORMAT(DATE_SUB(NOW(),INTERVAL 1 MONTH),'%Y-%m') THEN followers ELSE 0 END) AS last_followers
    FROM analytics WHERE user_id=%s
    """
    r = query_one(sql, (user_id,)) or {}
    def pct(a, b):
        a, b = int(a or 0), int(b or 0)
        if b == 0: return 100 if a > 0 else 0
        return round((a - b) / b * 100, 1)
    return {
        "likes":     {"this": int(r.get("this_likes",0)),     "last": int(r.get("last_likes",0)),     "pct": pct(r.get("this_likes",0),     r.get("last_likes",0))},
        "comments":  {"this": int(r.get("this_comments",0)),  "last": int(r.get("last_comments",0)),  "pct": pct(r.get("this_comments",0),  r.get("last_comments",0))},
        "shares":    {"this": int(r.get("this_shares",0)),     "last": int(r.get("last_shares",0)),    "pct": pct(r.get("this_shares",0),    r.get("last_shares",0))},
        "followers": {"this": int(r.get("this_followers",0)), "last": int(r.get("last_followers",0)), "pct": pct(r.get("this_followers",0), r.get("last_followers",0))},
    }