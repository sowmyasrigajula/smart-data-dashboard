import requests
from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required
from models.db import query_all, query_one, execute

movies_bp = Blueprint("movies", __name__, url_prefix="/api")

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMG  = "https://image.tmdb.org/t/p/w500"
TMDB_KEY  = "8265bd1679663a7ea12ac168da84d2e8"
HEADERS   = {"accept": "application/json"}

LANGUAGES = {
    "en":"English","hi":"Hindi","ta":"Tamil","te":"Telugu",
    "ml":"Malayalam","kn":"Kannada","bn":"Bengali","mr":"Marathi",
    "pa":"Punjabi","ja":"Japanese","ko":"Korean","fr":"French",
    "es":"Spanish","de":"German","zh":"Chinese"
}

def tmdb_get(path, params=None):
    p = {"api_key": TMDB_KEY, **(params or {})}
    r = requests.get(f"{TMDB_BASE}{path}", params=p, headers=HEADERS, timeout=10)
    return r.json() if r.ok else {}

def fmt_movie(m):
    title = m.get("title") or m.get("name","")
    return {
        "id":         m.get("id"),
        "title":      title,
        "overview":   (m.get("overview") or "")[:220],
        "poster":     (TMDB_IMG + m["poster_path"]) if m.get("poster_path") else None,
        "backdrop":   ("https://image.tmdb.org/t/p/w780" + m["backdrop_path"]) if m.get("backdrop_path") else None,
        "rating":     round(m.get("vote_average",0),1),
        "votes":      m.get("vote_count",0),
        "release":    m.get("release_date") or m.get("first_air_date",""),
        "language":   LANGUAGES.get(m.get("original_language",""), m.get("original_language","")),
        "lang_code":  m.get("original_language",""),
        "popularity": round(m.get("popularity",0),1),
        "media_type": m.get("media_type","movie"),
        "book_bms":   f"https://in.bookmyshow.com/explore/movies?q={requests.utils.quote(title)}",
        "google_book":f"https://www.google.com/search?q={requests.utils.quote(title+' book tickets')}",
    }

# ── Trending (with language filter via discover fallback) ──────────────────
@movies_bp.get("/movies/trending")
@jwt_required
def trending():
    media = request.args.get("media","movie")
    time  = request.args.get("time","week")
    lang  = request.args.get("lang","en")
    page  = request.args.get("page",1)

    if lang:
        # TMDB trending ignores language filter — use discover instead
        if media == "tv":
            data = tmdb_get("/discover/tv", {
                "with_original_language": lang,
                "sort_by": "popularity.desc",
                "page": page
            })
        else:
            data = tmdb_get("/discover/movie", {
                "with_original_language": lang,
                "sort_by": "popularity.desc",
                "page": page
            })
    else:
        m = "all" if media == "all" else media
        data = tmdb_get(f"/trending/{m}/{time}", {"page": page})

    results = [fmt_movie(m) for m in data.get("results",[])]
    return jsonify({
        "results":       results,
        "total_pages":   min(data.get("total_pages",1), 10),
        "total_results": data.get("total_results",0),
        "page":          data.get("page",1),
        "languages":     LANGUAGES,
    })

# ── Now Playing ────────────────────────────────────────────────────────────
@movies_bp.get("/movies/nowplaying")
@jwt_required
def now_playing():
    lang   = request.args.get("lang","en")
    region = request.args.get("region","IN")
    if lang:
        data = tmdb_get("/discover/movie", {
            "with_original_language": lang,
            "sort_by": "popularity.desc",
            "region": region,
            "page": 1
        })
    else:
        data = tmdb_get("/movie/now_playing", {"region": region})
    return jsonify({"results": [fmt_movie(m) for m in data.get("results",[])]})

# ── Upcoming ───────────────────────────────────────────────────────────────
@movies_bp.get("/movies/upcoming")
@jwt_required
def upcoming():
    lang   = request.args.get("lang","en")
    region = request.args.get("region","IN")
    if lang:
        data = tmdb_get("/discover/movie", {
            "with_original_language": lang,
            "sort_by": "primary_release_date.asc",
            "region": region,
            "page": 1
        })
    else:
        data = tmdb_get("/movie/upcoming", {"region": region})
    return jsonify({"results": [fmt_movie(m) for m in data.get("results",[])]})

# ── Search ─────────────────────────────────────────────────────────────────
@movies_bp.get("/movies/search")
@jwt_required
def search():
    q    = request.args.get("q","")
    lang = request.args.get("lang","")
    if not q:
        return jsonify({"results":[]})
    params = {"query": q}
    if lang:
        params["with_original_language"] = lang
    data = tmdb_get("/search/multi", params)
    results = [fmt_movie(m) for m in data.get("results",[]) if m.get("media_type") in ("movie","tv")]
    return jsonify({"results": results})

# ── Movie detail ───────────────────────────────────────────────────────────
@movies_bp.get("/movies/<int:movie_id>")
@jwt_required
def movie_detail(movie_id):
    data   = tmdb_get(f"/movie/{movie_id}", {"append_to_response":"credits,videos"})
    cast   = [{"name":c["name"],"character":c["character"],
               "photo":(TMDB_IMG+c["profile_path"]) if c.get("profile_path") else None}
              for c in (data.get("credits") or {}).get("cast",[])[:8]]
    videos = [v for v in (data.get("videos") or {}).get("results",[]) if v.get("site")=="YouTube"]
    trailer = videos[0]["key"] if videos else None
    title   = data.get("title","")
    return jsonify({
        **fmt_movie(data),
        "runtime":       data.get("runtime"),
        "tagline":       data.get("tagline",""),
        "genres":        [g["name"] for g in data.get("genres",[])],
        "cast":          cast,
        "trailer_embed": f"https://www.youtube.com/embed/{trailer}" if trailer else None,
        "book_bms":      f"https://in.bookmyshow.com/explore/movies?q={requests.utils.quote(title)}",
        "google_book":   f"https://www.google.com/search?q={requests.utils.quote(title+' book tickets online')}",
    })

# ── Likes ──────────────────────────────────────────────────────────────────
@movies_bp.post("/movies/<int:movie_id>/like")
@jwt_required
def toggle_like(movie_id):
    uid  = g.current_user["id"]
    data = request.get_json() or {}
    existing = query_one("SELECT id FROM movie_likes WHERE user_id=%s AND movie_id=%s", (uid, movie_id))
    if existing:
        execute("DELETE FROM movie_likes WHERE user_id=%s AND movie_id=%s", (uid, movie_id))
        action = "unliked"
    else:
        execute(
            "INSERT INTO movie_likes (user_id, movie_id, movie_title, movie_poster, lang_code) VALUES (%s,%s,%s,%s,%s)",
            (uid, movie_id, data.get("title",""), data.get("poster",""), data.get("lang_code",""))
        )
        action = "liked"
    count = query_one("SELECT COUNT(*) as cnt FROM movie_likes WHERE movie_id=%s", (movie_id,))
    return jsonify({"action": action, "likes": count["cnt"] if count else 0})

@movies_bp.get("/movies/<int:movie_id>/like")
@jwt_required
def get_like(movie_id):
    uid   = g.current_user["id"]
    liked = query_one("SELECT id FROM movie_likes WHERE user_id=%s AND movie_id=%s", (uid, movie_id))
    count = query_one("SELECT COUNT(*) as cnt FROM movie_likes WHERE movie_id=%s", (movie_id,))
    return jsonify({"liked": bool(liked), "likes": count["cnt"] if count else 0})

# ── Trending by likes (our own dashboard) ─────────────────────────────────
@movies_bp.get("/movies/liked/trending")
@jwt_required
def liked_trending():
    uid = g.current_user["id"]
    # Top liked movies across all users
    top = query_all("""
        SELECT movie_id, movie_title, movie_poster, lang_code,
               COUNT(*) as like_count
        FROM movie_likes
        GROUP BY movie_id, movie_title, movie_poster, lang_code
        ORDER BY like_count DESC LIMIT 20
    """)
    # Current user's likes
    my_likes = {r["movie_id"] for r in query_all(
        "SELECT movie_id FROM movie_likes WHERE user_id=%s", (uid,)
    )}
    for row in top:
        row["liked_by_me"] = row["movie_id"] in my_likes
    return jsonify({"trending": top})

@movies_bp.get("/movies/liked/mine")
@jwt_required
def my_likes():
    uid = g.current_user["id"]
    rows = query_all(
        "SELECT movie_id, movie_title, movie_poster, lang_code, created_at FROM movie_likes WHERE user_id=%s ORDER BY created_at DESC",
        (uid,)
    )
    return jsonify({"liked": rows})