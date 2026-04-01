import requests, re
from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required
from models.db import query_all, query_one, execute

crypto_bp = Blueprint("crypto", __name__, url_prefix="/api")

def get_usd_to_inr():
    try:
        url = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json"
        r = requests.get(url, timeout=8)
        if r.ok:
            return float(r.json().get("usd", {}).get("inr", 83.5))
    except Exception:
        pass
    return 83.5

def _parse_goldpricesindia():
    """Scrape live gold & silver rates from goldpricesindia.com — city-wise Indian market rates."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        }
        r = requests.get("https://www.goldpricesindia.com/", headers=headers, timeout=12)
        if not r.ok:
            return None

        text = r.text

        # Extract exact per-gram values from hidden form fields
        def extract_field(name):
            m = re.search(r'name="' + name + r'"[^>]*value="([\d.]+)"', text)
            if not m:
                m = re.search(r'value="([\d.]+)"[^>]*name="' + name + r'"', text)
            return float(m.group(1)) if m else None

        # Primary: Hyderabad rates (most relevant for this project)
        gold_24 = extract_field("goldhyderabad") or extract_field("goldgoa")
        gold_22 = extract_field("goldhyderabad22") or extract_field("goldgoa22")
        silver   = extract_field("silverhyderabad") or extract_field("silvergoa")  # per kg

        if not gold_24:
            return None

        from datetime import date
        return {
            "gold_24_pg": round(gold_24, 2),
            "gold_22_pg": round(gold_22, 2) if gold_22 else round(gold_24 * 22/24, 2),
            "gold_18_pg": round(gold_24 * 18/24, 2),
            "silver_pg":  round(silver / 1000, 2) if silver else None,  # convert kg to gram
            "date":       date.today().isoformat(),
            "source":     "GoldPricesIndia",
        }
    except Exception as e:
        print("[goldpricesindia] error: {}".format(e))
        return None

def _build_history(today, usd_to_inr, gold_24_pg, gold_22_pg, gold_18_pg, silver_pg):
    """Build 7-day history using fawazahmed0 historical rates scaled to today's Indian prices."""
    from datetime import timedelta
    TROY = 31.1035
    history = {"gold24": [], "gold22": [], "gold18": [], "silver": []}
    try:
        # Get today's international XAU spot to use as base ratio
        base_r = requests.get(
            f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/xau.json",
            timeout=8
        )
        if not base_r.ok:
            return history
        base_inr_per_oz = float(base_r.json().get("xau", {}).get("inr", 0))
        base_xag_inr_per_oz = float(base_r.json().get("xau", {}).get("xag", 1)) or 1

        # Get XAG base
        xag_r = requests.get(
            f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/xag.json",
            timeout=8
        )
        base_xag_inr = float(xag_r.json().get("xag", {}).get("inr", 0)) if xag_r.ok else 0

        if not base_inr_per_oz:
            return history

        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            date_str = d.isoformat()
            try:
                hr = requests.get(
                    f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{date_str}/v1/currencies/xau.json",
                    timeout=6
                )
                if not hr.ok:
                    continue
                hist_inr_per_oz = float(hr.json().get("xau", {}).get("inr", 0))
                if not hist_inr_per_oz:
                    continue

                # Scale today's Indian retail price by the international rate ratio
                ratio = hist_inr_per_oz / base_inr_per_oz
                g24 = round(gold_24_pg * ratio, 2)
                g22 = round(gold_22_pg * ratio, 2)
                g18 = round(gold_18_pg * ratio, 2)

                history["gold24"].append({"date": date_str, "price_inr": g24, "price_usd": round(g24 / usd_to_inr, 4)})
                history["gold22"].append({"date": date_str, "price_inr": g22, "price_usd": round(g22 / usd_to_inr, 4)})
                history["gold18"].append({"date": date_str, "price_inr": g18, "price_usd": round(g18 / usd_to_inr, 4)})

                # Silver history
                if silver_pg and base_xag_inr:
                    xag_hr = requests.get(
                        f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{date_str}/v1/currencies/xag.json",
                        timeout=6
                    )
                    if xag_hr.ok:
                        hist_xag_inr = float(xag_hr.json().get("xag", {}).get("inr", 0))
                        if hist_xag_inr:
                            xag_ratio = hist_xag_inr / base_xag_inr
                            spg = round(silver_pg * xag_ratio, 2)
                            history["silver"].append({"date": date_str, "price_inr": spg, "price_usd": round(spg / usd_to_inr, 4)})
            except Exception:
                continue
    except Exception as e:
        print(f"[metals history] error: {e}")
    return history
@jwt_required
def get_crypto():
    user_id = g.current_user["id"]
    usd_to_inr = get_usd_to_inr()
    resp = requests.get(
        "https://api.coingecko.com/api/v3/coins/markets",
        params={"vs_currency": "usd", "order": "market_cap_desc", "per_page": 10,
                "page": 1, "sparkline": True, "price_change_percentage": "1h,24h,7d"},
        timeout=10,
    )
    if not resp.ok:
        return jsonify({"message": "Failed to fetch crypto data"}), 502
    counts = query_all("SELECT coin_id, vote, COUNT(*) as cnt FROM crypto_interest GROUP BY coin_id, vote")
    interest_map = {}
    for row in counts:
        cid = row["coin_id"]
        if cid not in interest_map:
            interest_map[cid] = {"interested": 0, "not_interested": 0}
        if row["vote"] == 1:
            interest_map[cid]["interested"] = row["cnt"]
        else:
            interest_map[cid]["not_interested"] = row["cnt"]
    user_votes = query_all("SELECT coin_id, vote FROM crypto_interest WHERE user_id=%s", (user_id,))
    user_vote_map = {r["coin_id"]: r["vote"] for r in user_votes}
    coins = []
    for c in resp.json():
        sparkline = (c.get("sparkline_in_7d") or {}).get("price", [])
        step = max(1, len(sparkline) // 24)
        sampled = sparkline[::step][:24]
        cid = c["id"]
        price_usd = c["current_price"] or 0
        coins.append({
            "id": cid, "name": c["name"], "symbol": c["symbol"].upper(),
            "price_usd": price_usd,
            "price_inr": round(price_usd * usd_to_inr, 2),
            "usd_to_inr": round(usd_to_inr, 2),
            "change_1h":  c.get("price_change_percentage_1h_in_currency", 0) or 0,
            "change_24h": c.get("price_change_percentage_24h_in_currency", 0) or 0,
            "change_7d":  c.get("price_change_percentage_7d_in_currency", 0) or 0,
            "high_24h_inr": round((c.get("high_24h", 0) or 0) * usd_to_inr, 2),
            "low_24h_inr":  round((c.get("low_24h", 0) or 0) * usd_to_inr, 2),
            "market_cap_inr": round((c["market_cap"] or 0) * usd_to_inr, 0),
            "image": c["image"], "sparkline": sampled,
            "interested":     interest_map.get(cid, {}).get("interested", 0),
            "not_interested": interest_map.get(cid, {}).get("not_interested", 0),
            "user_vote": user_vote_map.get(cid, None),
        })
    return jsonify({"coins": coins, "usd_to_inr": round(usd_to_inr, 2)})

@crypto_bp.post("/crypto/<coin_id>/interest")
@jwt_required
def set_interest(coin_id):
    user_id = g.current_user["id"]
    data = request.get_json() or {}
    vote = data.get("vote")
    if vote not in (0, 1):
        return jsonify({"message": "vote must be 0 or 1"}), 400
    existing = query_one("SELECT id, vote FROM crypto_interest WHERE user_id=%s AND coin_id=%s", (user_id, coin_id))
    if existing:
        if existing["vote"] == vote:
            execute("DELETE FROM crypto_interest WHERE user_id=%s AND coin_id=%s", (user_id, coin_id))
            return jsonify({"action": "removed"})
        else:
            execute("UPDATE crypto_interest SET vote=%s WHERE user_id=%s AND coin_id=%s", (vote, user_id, coin_id))
            return jsonify({"action": "updated"})
    else:
        execute("INSERT INTO crypto_interest (user_id, coin_id, vote) VALUES (%s,%s,%s)", (user_id, coin_id, vote))
        return jsonify({"action": "added"})

@crypto_bp.get("/commodities")
@jwt_required
def get_commodities():
    return get_metals_data()

@crypto_bp.get("/metals")
@jwt_required
def get_metals():
    return get_metals_data()

def get_metals_data():
    from datetime import date, timedelta
    usd_to_inr = get_usd_to_inr()
    today = date.today()
    result = []

    data = _parse_goldpricesindia()

    if data:
        g24 = data["gold_24_pg"]
        g22 = data["gold_22_pg"]
        g18 = data["gold_18_pg"]
        spg = data.get("silver_pg")

        # Build 7-day history
        history = _build_history(today, usd_to_inr, g24, g22, g18, spg)

        variants = [
            ("24K Gold", "XAU_24K", "gold24", g24, "Pure gold 99.9% purity - GoldPricesIndia", history["gold24"]),
            ("22K Gold", "XAU_22K", "gold22", g22, "Hallmark jewellery 91.6% purity - GoldPricesIndia", history["gold22"]),
            ("18K Gold", "XAU_18K", "gold18", g18, "Mixed alloy jewellery 75% purity - GoldPricesIndia", history["gold18"]),
        ]
        for name, sym, cls, pg, note, hist in variants:
            result.append({
                "name": name, "symbol": sym, "icon": cls, "cls": cls, "note": note,
                "per_gram_inr": round(pg, 2),
                "per_10g_inr": round(pg * 10, 2),
                "per_oz_inr": round(pg * 31.1035, 2),
                "per_gram_usd": round(pg / usd_to_inr, 4),
                "usd_to_inr": round(usd_to_inr, 2),
                "unit": "per gram",
                "source": "GoldPricesIndia",
                "date": data["date"],
                "history": hist,
            })

        if spg:
            result.append({
                "name": "Silver", "symbol": "XAG", "icon": "silver", "cls": "silver",
                "note": "999 fine silver - GoldPricesIndia",
                "per_gram_inr": round(spg, 2),
                "per_10g_inr": round(spg * 10, 2),
                "per_oz_inr": round(spg * 31.1035, 2),
                "per_gram_usd": round(spg / usd_to_inr, 4),
                "usd_to_inr": round(usd_to_inr, 2),
                "unit": "per gram",
                "source": "GoldPricesIndia",
                "date": data["date"],
                "history": history["silver"],
            })
    else:
        # Fallback: fawazahmed0 spot prices
        print("[metals] GoldPricesIndia unavailable, using fawazahmed0 fallback")
        TROY = 31.1035
        for sym_key in ["xau", "xag"]:
            try:
                r = requests.get(
                    f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/{sym_key}.json",
                    timeout=8
                )
                if not r.ok:
                    continue
                price_per_oz_usd = float(r.json().get(sym_key, {}).get("usd", 0))
                if not price_per_oz_usd:
                    continue
                pg = round((price_per_oz_usd / TROY) * usd_to_inr, 2)
                if sym_key == "xau":
                    for name, sym, ratio, cls, note in [
                        ("24K Gold", "XAU_24K", 1.0,    "gold24", "Pure gold 99.9% purity"),
                        ("22K Gold", "XAU_22K", 22/24,  "gold22", "Hallmark jewellery 91.6%"),
                        ("18K Gold", "XAU_18K", 18/24,  "gold18", "Mixed alloy 75% purity"),
                    ]:
                        p = round(pg * ratio, 2)
                        result.append({
                            "name": name, "symbol": sym, "icon": cls, "cls": cls, "note": note,
                            "per_gram_inr": p, "per_10g_inr": round(p*10, 2),
                            "per_oz_inr": round(p*31.1035, 2),
                            "per_gram_usd": round(p/usd_to_inr, 4),
                            "usd_to_inr": round(usd_to_inr, 2), "unit": "per gram",
                            "source": "fawazahmed0", "history": [],
                        })
                else:
                    result.append({
                        "name": "Silver", "symbol": "XAG", "icon": "silver", "cls": "silver",
                        "note": "999 fine silver spot price",
                        "per_gram_inr": pg, "per_10g_inr": round(pg*10, 2),
                        "per_oz_inr": round(pg*31.1035, 2),
                        "per_gram_usd": round(pg/usd_to_inr, 4),
                        "usd_to_inr": round(usd_to_inr, 2), "unit": "per gram",
                        "source": "fawazahmed0", "history": [],
                    })
            except Exception as e:
                print(f"[metals fallback] {sym_key}: {e}")

    return jsonify(result) if result else jsonify([])