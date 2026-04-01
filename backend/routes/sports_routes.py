import requests
from datetime import date
from flask import Blueprint, jsonify, request
from jwt_utils import jwt_required

sports_bp = Blueprint("sports", __name__, url_prefix="/api/sports")

BASE = "https://www.thesportsdb.com/api/v1/json/123"

def sdb(endpoint, params=None):
    r = requests.get(f"{BASE}/{endpoint}", params=params, timeout=10)
    if not r.text.strip():
        return {}
    r.raise_for_status()
    return r.json()

def current_season():
    """Return the most likely current season string based on today's date."""
    today = date.today()
    y = today.year
    m = today.month
    # Most leagues: Aug–May season spans two years; summer leagues use single year
    if m >= 8:
        return f"{y}-{y+1}"
    else:
        return f"{y-1}-{y}"

def best_season_for(league_id):
    """Try current season first, fall back to previous, then no season param."""
    seasons_to_try = [current_season(), str(date.today().year)]
    prev = current_season()
    parts = prev.split("-")
    if len(parts) == 2:
        seasons_to_try.append(f"{int(parts[0])-1}-{int(parts[1])-1}")
    seasons_to_try.append(None)  # fallback: no season param

    for s in seasons_to_try:
        params = {"l": league_id}
        if s:
            params["s"] = s
        try:
            data = sdb("lookuptable.php", params)
            rows = data.get("table") or []
            if rows:
                return rows, s
        except Exception:
            continue
    return [], None

IPL_LEAGUE_ID = "4460"

# Simple in-memory cache (5 min)
_ipl_cache = {"data": None, "ts": 0}

@sports_bp.get("/ipl")
@jwt_required
def get_ipl():
    import time
    now = time.time()
    if _ipl_cache["data"] is not None and now - _ipl_cache["ts"] < 300:
        return jsonify(_ipl_cache["data"])

    today = date.today()
    today_str = today.isoformat()
    season = str(today.year)

    try:
        data = sdb("eventsseason.php", {"id": IPL_LEAGUE_ID, "s": season})
        events = data.get("events") or []
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    def local_date(e):
        return e.get("dateEventLocal") or e.get("dateEvent") or ""

    finished = [e for e in events if local_date(e) <= today_str and e.get("intHomeScore") is not None]
    upcoming = [e for e in events if local_date(e) >= today_str and e.get("intHomeScore") is None]

    def fmt(e):
        return {
            "id":         e.get("idEvent"),
            "date":       e.get("dateEventLocal") or e.get("dateEvent"),
            "time_local": (e.get("strTimeLocal") or "")[:5],
            "home":       e.get("strHomeTeam"),
            "away":       e.get("strAwayTeam"),
            "home_badge": e.get("strHomeTeamBadge", ""),
            "away_badge": e.get("strAwayTeamBadge", ""),
            "score_home": e.get("intHomeScore"),
            "score_away": e.get("intAwayScore"),
            "result":     e.get("strResult", ""),
            "venue":      e.get("strVenue", ""),
            "city":       e.get("strCity", ""),
            "status":     e.get("strStatus", ""),
            "round":      e.get("intRound", ""),
        }

    # Points table from finished matches
    teams = {}
    for e in finished:
        for t in [e.get("strHomeTeam"), e.get("strAwayTeam")]:
            if t and t not in teams:
                teams[t] = {"team": t, "p": 0, "w": 0, "l": 0, "pts": 0,
                            "badge": e.get("strHomeTeamBadge","") if t == e.get("strHomeTeam") else e.get("strAwayTeamBadge","")}
        hs, aws = e.get("intHomeScore"), e.get("intAwayScore")
        ht, at  = e.get("strHomeTeam"), e.get("strAwayTeam")
        result  = e.get("strResult", "")
        if hs is None or aws is None or not ht or not at:
            continue
        teams[ht]["p"] += 1; teams[at]["p"] += 1
        if result and ht.split()[0].lower() in result.lower():
            teams[ht]["w"] += 1; teams[ht]["pts"] += 2; teams[at]["l"] += 1
        elif result and at.split()[0].lower() in result.lower():
            teams[at]["w"] += 1; teams[at]["pts"] += 2; teams[ht]["l"] += 1

    points_table = sorted(teams.values(), key=lambda x: (-x["pts"], -x["w"]))

    result = {
        "season":        season,
        "results":       [fmt(e) for e in reversed(finished[-8:])],
        "upcoming":      [fmt(e) for e in upcoming[:10]],
        "points_table":  points_table,
        "total_matches": len(events),
    }
    _ipl_cache["data"] = result
    _ipl_cache["ts"] = now
    return jsonify(result)

# ── League table (standings) ─────────────────────────────────────────────────

@sports_bp.get("/table")
@jwt_required
def league_table():
    league_id = request.args.get("league", "4328")
    season = request.args.get("season", "")

    if season:
        data = sdb("lookuptable.php", {"l": league_id, "s": season})
        rows = data.get("table") or []
        used_season = season
    else:
        rows, used_season = best_season_for(league_id)

    result = []
    for t in rows:
        result.append({
            "pos": t.get("intRank"),
            "team": t.get("strTeam"),
            "badge": (t.get("strTeamBadge") or "") + "/tiny",
            "played": t.get("intPlayed"),
            "won": t.get("intWin"),
            "drawn": t.get("intDraw"),
            "lost": t.get("intLoss"),
            "gf": t.get("intGoalsFor"),
            "ga": t.get("intGoalsAgainst"),
            "gd": t.get("intGoalDifference"),
            "points": t.get("intPoints"),
            "form": t.get("strForm"),
            "description": t.get("strDescription") or "",
            "updated": t.get("dateUpdated") or "",
        })
    return jsonify({"rows": result, "season": used_season or ""})

# ── Next events for a league ─────────────────────────────────────────────────
@sports_bp.get("/schedule")
@jwt_required
def schedule():
    league_id = request.args.get("league", "4328")
    season = request.args.get("season", "")

    # Try eventsseason for upcoming (status != finished), fall back to eventsnextleague
    events = []
    used_season = season or current_season()

    # First try: season-based events filtered to upcoming
    try:
        data = sdb("eventsseason.php", {"id": league_id, "s": used_season})
        all_events = data.get("events") or []
        today_str = date.today().isoformat()
        upcoming = [e for e in all_events if (e.get("dateEvent") or "") >= today_str]
        events = upcoming[:15]
    except Exception:
        pass

    # Fallback: eventsnextleague
    if not events:
        try:
            data = sdb("eventsnextleague.php", {"id": league_id})
            events = data.get("events") or []
        except Exception:
            pass

    result = []
    for e in events:
        result.append({
            "id": e.get("idEvent"),
            "date": e.get("dateEvent"),
            "time": (e.get("strTime") or "")[:5],
            "home": e.get("strHomeTeam"),
            "away": e.get("strAwayTeam"),
            "home_badge": (e.get("strHomeTeamBadge") or "") + "/tiny",
            "away_badge": (e.get("strAwayTeamBadge") or "") + "/tiny",
            "venue": e.get("strVenue"),
            "league": e.get("strLeague"),
            "sport": e.get("strSport"),
            "season": e.get("strSeason"),
            "status": e.get("strStatus") or "Scheduled",
            "score_home": e.get("intHomeScore"),
            "score_away": e.get("intAwayScore"),
        })
    return jsonify({"events": result, "season": used_season})

# ── Past results for a league ─────────────────────────────────────────────────
@sports_bp.get("/results")
@jwt_required
def results():
    league_id = request.args.get("league", "4328")
    season = request.args.get("season", "")
    used_season = season or current_season()

    events = []

    # Try: season-based events filtered to finished
    try:
        data = sdb("eventsseason.php", {"id": league_id, "s": used_season})
        all_events = data.get("events") or []
        today_str = date.today().isoformat()
        finished = [e for e in all_events if (e.get("dateEvent") or "") < today_str]
        events = list(reversed(finished[-15:]))
    except Exception:
        pass

    # Fallback: eventspastleague
    if not events:
        try:
            data = sdb("eventspastleague.php", {"id": league_id})
            raw = data.get("events") or []
            events = list(reversed(raw[-15:]))
        except Exception:
            pass

    result = []
    for e in events:
        result.append({
            "id": e.get("idEvent"),
            "date": e.get("dateEvent"),
            "home": e.get("strHomeTeam"),
            "away": e.get("strAwayTeam"),
            "home_badge": (e.get("strHomeTeamBadge") or "") + "/tiny",
            "away_badge": (e.get("strAwayTeamBadge") or "") + "/tiny",
            "score_home": e.get("intHomeScore"),
            "score_away": e.get("intAwayScore"),
            "league": e.get("strLeague"),
            "season": e.get("strSeason"),
            "venue": e.get("strVenue"),
            "status": e.get("strStatus") or "FT",
        })
    return jsonify({"events": result, "season": used_season})

# ── Search teams ──────────────────────────────────────────────────────────────
@sports_bp.get("/team/search")
@jwt_required
def search_team():
    q = request.args.get("q", "")
    if not q:
        return jsonify([])
    data = sdb("searchteams.php", {"t": q})
    teams = data.get("teams") or []
    result = []
    for t in teams[:6]:
        team_id = t.get("idTeam")
        # Fetch last 5 events for this team (current season form)
        recent_matches = []
        try:
            ev = sdb("eventslast.php", {"id": team_id})
            last_events = ev.get("results") or []
            for e in last_events[-5:]:
                recent_matches.append({
                    "date": e.get("dateEvent"),
                    "home": e.get("strHomeTeam"),
                    "away": e.get("strAwayTeam"),
                    "score_home": e.get("intHomeScore"),
                    "score_away": e.get("intAwayScore"),
                    "season": e.get("strSeason"),
                    "league": e.get("strLeague"),
                    "status": e.get("strStatus") or "FT",
                })
        except Exception:
            pass

        # Next event
        next_match = None
        try:
            nev = sdb("eventsnext.php", {"id": team_id})
            next_events = nev.get("events") or []
            if next_events:
                ne = next_events[0]
                next_match = {
                    "date": ne.get("dateEvent"),
                    "time": (ne.get("strTime") or "")[:5],
                    "home": ne.get("strHomeTeam"),
                    "away": ne.get("strAwayTeam"),
                    "league": ne.get("strLeague"),
                    "season": ne.get("strSeason"),
                    "venue": ne.get("strVenue"),
                }
        except Exception:
            pass

        result.append({
            "id": team_id,
            "name": t.get("strTeam"),
            "sport": t.get("strSport"),
            "league": t.get("strLeague"),
            "country": t.get("strCountry"),
            "badge": (t.get("strTeamBadge") or "") + "/small",
            "stadium": t.get("strStadium"),
            "formed": t.get("intFormedYear"),
            "description": (t.get("strDescriptionEN") or "")[:200],
            "recent_matches": recent_matches,
            "next_match": next_match,
        })
    return jsonify(result)

# ── Team players ──────────────────────────────────────────────────────────────
@sports_bp.get("/team/<team_id>/players")
@jwt_required
def team_players(team_id):
    data = sdb("lookup_all_players.php", {"id": team_id})
    players = data.get("player") or []

    # Group by status/position for better display
    result = []
    for p in players:
        status = (p.get("strStatus") or "Active").strip()
        position = (p.get("strPosition") or "").strip()
        thumb = p.get("strThumb") or ""
        cutout = p.get("strCutout") or ""
        render = p.get("strRender") or ""

        # Best image: prefer cutout > render > thumb
        best_img = cutout or render or thumb

        result.append({
            "id": p.get("idPlayer"),
            "name": p.get("strPlayer"),
            "last_name": p.get("strLastName") or "",
            "position": position,
            "nationality": p.get("strNationality") or "",
            "birth_date": p.get("dateBorn") or "",
            "birth_location": p.get("strBirthLocation") or "",
            "height": p.get("strHeight") or "",
            "weight": p.get("strWeight") or "",
            "number": p.get("strNumber") or "",
            "status": status,
            "side": p.get("strSide") or "",
            "wage": p.get("strWage") or "",
            "signing": p.get("strSigning") or "",
            "agent": p.get("strAgent") or "",
            "kit": p.get("strKit") or "",
            "ethnicity": p.get("strEthnicity") or "",
            "sport": p.get("strSport") or "",
            "team": p.get("strTeam") or "",
            "national_team": p.get("strTeam2") or "",
            "thumb": thumb,
            "cutout": cutout,
            "render": render,
            "best_img": best_img,
            "fanart": [
                f for f in [
                    p.get("strFanart1"), p.get("strFanart2"),
                    p.get("strFanart3"), p.get("strFanart4")
                ] if f
            ],
            "facebook": p.get("strFacebook") or "",
            "twitter": p.get("strTwitter") or "",
            "instagram": p.get("strInstagram") or "",
            "youtube": p.get("strYoutube") or "",
            "website": p.get("strWebsite") or "",
            "description": (p.get("strDescriptionEN") or "")[:300],
        })

    # Sort: Active players first, then by position group
    pos_order = {"Goalkeeper": 0, "Centre-Back": 1, "Right-Back": 1, "Left-Back": 1,
                 "Defensive Midfield": 2, "Central Midfield": 2, "Attacking Midfield": 3,
                 "Right Winger": 3, "Left Winger": 3, "Centre-Forward": 4, "Striker": 4}
    def sort_key(p):
        active = 0 if p["status"] == "Active" else 1
        pos_rank = pos_order.get(p["position"], 5)
        return (active, pos_rank, p["name"])

    result.sort(key=sort_key)
    return jsonify(result)

# ── Player search ─────────────────────────────────────────────────────────────
import re

def parse_cricket_stats(desc):
    """Extract batting/bowling stats from a player description string."""
    if not desc:
        return None
    text = desc.lower()
    # Only attempt for cricket-related descriptions
    cricket_keywords = ["cricket", "batsman", "bowler", "wicket", "innings", "run", "century", "odi", "test", "t20", "ipl"]
    if not any(k in text for k in cricket_keywords):
        return None

    def extract(patterns, src):
        for pat in patterns:
            m = re.search(pat, src, re.IGNORECASE)
            if m:
                try:
                    return float(m.group(1).replace(",", ""))
                except Exception:
                    pass
        return None

    batting = {
        "runs":       extract([r"(\d[\d,]+)\s*(?:international\s+)?runs", r"scored\s+(\d[\d,]+)\s*runs"], desc),
        "average":    extract([r"batting\s+average\s+of\s+([\d.]+)", r"average\s+of\s+([\d.]+)"], desc),
        "strike_rate":extract([r"strike\s+rate\s+of\s+([\d.]+)", r"strike\s+rate[:\s]+([\d.]+)"], desc),
        "centuries":  extract([r"(\d+)\s+(?:international\s+)?centuries", r"(\d+)\s+hundreds"], desc),
        "fifties":    extract([r"(\d+)\s+(?:international\s+)?fifties", r"(\d+)\s+half.centuries"], desc),
    }
    bowling = {
        "wickets":    extract([r"(\d+)\s+(?:international\s+)?wickets", r"took\s+(\d+)\s+wickets"], desc),
        "economy":    extract([r"economy\s+(?:rate\s+)?(?:of\s+)?([\d.]+)", r"economy[:\s]+([\d.]+)"], desc),
        "bowling_avg":extract([r"bowling\s+average\s+of\s+([\d.]+)"], desc),
    }
    # Return only if we found at least one stat
    has_batting  = any(v is not None for v in batting.values())
    has_bowling  = any(v is not None for v in bowling.values())
    if not has_batting and not has_bowling:
        return None
    return {"batting": batting, "bowling": bowling}


def format_player(p, full_desc=False):
    desc = p.get("strDescriptionEN") or ""
    sport = p.get("strSport") or ""
    cricket_stats = None
    if "cricket" in sport.lower() or "cricket" in desc.lower():
        cricket_stats = parse_cricket_stats(desc)
    return {
        "id": p.get("idPlayer"),
        "name": p.get("strPlayer"),
        "team": p.get("strTeam"),
        "sport": sport,
        "position": p.get("strPosition"),
        "nationality": p.get("strNationality"),
        "birth_date": p.get("dateBorn"),
        "height": p.get("strHeight"),
        "weight": p.get("strWeight"),
        "thumb": (p.get("strThumb") or "") + "/small",
        "facebook": p.get("strFacebook") or "",
        "twitter": p.get("strTwitter") or "",
        "instagram": p.get("strInstagram") or "",
        "youtube": p.get("strYoutube") or "",
        "website": p.get("strWebsite") or "",
        "description": desc[:400] if not full_desc else desc,
        "cricket_stats": cricket_stats,
    }


@sports_bp.get("/player/search")
@jwt_required
def search_player():
    q = request.args.get("q", "")
    if not q:
        return jsonify([])
    data = sdb("searchplayers.php", {"p": q})
    players = data.get("player") or []
    return jsonify([format_player(p) for p in (players or [])[:8]])


# ── Player detail (full) ──────────────────────────────────────────────────────
@sports_bp.get("/player/<player_id>")
@jwt_required
def player_detail(player_id):
    data = sdb("lookupplayer.php", {"id": player_id})
    players = data.get("players") or []
    if not players:
        return jsonify({"message": "Player not found"}), 404
    return jsonify(format_player(players[0], full_desc=True))


# ── Player autocomplete (lightweight) ────────────────────────────────────────
@sports_bp.get("/player/suggest")
@jwt_required
def suggest_player():
    q = request.args.get("q", "")
    sport = request.args.get("sport", "")
    if len(q) < 2:
        return jsonify([])
    data = sdb("searchplayers.php", {"p": q})
    players = data.get("player") or []
    result = []
    for p in (players or [])[:8]:
        s = p.get("strSport") or ""
        if sport and sport.lower() not in s.lower():
            continue
        result.append({
            "id": p.get("idPlayer"),
            "name": p.get("strPlayer"),
            "team": p.get("strTeam"),
            "sport": s,
            "thumb": (p.get("strThumb") or "") + "/tiny",
        })
    return jsonify(result[:6])

# ── Team autocomplete suggest ─────────────────────────────────────────────────
@sports_bp.get("/team/suggest")
@jwt_required
def suggest_team():
    q = request.args.get("q", "")
    if len(q) < 2:
        return jsonify([])
    data = sdb("searchteams.php", {"t": q})
    teams = data.get("teams") or []
    result = []
    for t in (teams or [])[:6]:
        result.append({
            "id": t.get("idTeam"),
            "name": t.get("strTeam"),
            "sport": t.get("strSport"),
            "thumb": (t.get("strTeamBadge") or "") + "/tiny",
        })
    return jsonify(result)


# ── Leagues list ──────────────────────────────────────────────────────────────
@sports_bp.get("/leagues")
@jwt_required
def leagues():
    sport = request.args.get("sport", "Soccer")
    data = sdb("search_all_leagues.php", {"s": sport})
    leagues_data = data.get("leagues") or data.get("countrys") or []
    result = []
    for l in leagues_data[:30]:
        result.append({
            "id": l.get("idLeague"),
            "name": l.get("strLeague"),
            "sport": l.get("strSport"),
            "country": l.get("strCountry"),
            "badge": (l.get("strBadge") or "") + "/tiny",
        })
    return jsonify(result)
