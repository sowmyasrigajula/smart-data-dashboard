import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Blueprint, jsonify, request
from jwt_utils import jwt_required

stocks_bp = Blueprint("stocks", __name__, url_prefix="/api")

NIFTY50 = [
    "RELIANCE.NS","TCS.NS","HDFCBANK.NS","INFY.NS","ICICIBANK.NS",
    "HINDUNILVR.NS","SBIN.NS","BHARTIARTL.NS","ITC.NS","KOTAKBANK.NS",
    "LT.NS","AXISBANK.NS","MARUTI.NS","SUNPHARMA.NS","WIPRO.NS",
]

INDICES = [("^NSEI", "Nifty 50"), ("^BSESN", "Sensex")]

def _yahoo(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        r = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
            params={"interval": "1d", "range": "7d"},
        )
        if not r.ok:
            return None
        d = r.json()
        result = d["chart"]["result"][0]
        meta   = result["meta"]
        ts     = result.get("timestamp", [])
        closes = result["indicators"]["quote"][0].get("close", [])
        import datetime
        history = [
            {"date": datetime.date.fromtimestamp(t).isoformat(), "price": round(c, 2)}
            for t, c in zip(ts, closes) if c
        ]
        price      = round(meta.get("regularMarketPrice", 0), 2)
        prev_close = round(meta.get("chartPreviousClose", 0), 2)
        change     = round(price - prev_close, 2)
        change_pct = round((change / max(prev_close, 1)) * 100, 2)
        return {
            "symbol":     symbol.replace(".NS", "").replace(".BO", ""),
            "name":       meta.get("longName") or meta.get("shortName", ""),
            "price":      price,
            "prev_close": prev_close,
            "change":     change,
            "change_pct": change_pct,
            "high":       round(meta.get("regularMarketDayHigh", 0), 2),
            "low":        round(meta.get("regularMarketDayLow", 0), 2),
            "currency":   meta.get("currency", "INR"),
            "history":    history[-7:],
        }
    except Exception as e:
        print(f"[stocks] {symbol}: {e}")
        return None


def _fetch_parallel(symbols, max_workers=8):
    """Fetch multiple symbols concurrently."""
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(_yahoo, s): s for s in symbols}
        for f in as_completed(futures):
            sym = futures[f]
            try:
                data = f.result()
                if data:
                    results[sym] = data
            except Exception:
                pass
    # preserve original order
    return [results[s] for s in symbols if s in results]


@stocks_bp.get("/stocks")
@jwt_required
def get_stocks():
    symbols = request.args.get("symbols", "")
    if symbols:
        syms = [s.strip() for s in symbols.split(",") if s.strip()]
    else:
        syms = NIFTY50

    # Fetch stocks + indices in parallel together
    all_syms   = syms + [s for s, _ in INDICES]
    all_data   = _fetch_parallel(all_syms)

    idx_syms   = {s for s, _ in INDICES}
    stocks     = [d for d in all_data if d["symbol"] not in {s.replace("^","") for s,_ in INDICES}]
    raw_indices = {d["symbol"]: d for d in all_data if d not in stocks}

    # Build indices with friendly names
    indices = []
    for sym, label in INDICES:
        key = sym.replace("^", "")
        # match by original symbol fetch
        match = next((d for d in all_data if d.get("symbol","").upper() == key.upper()), None)
        if match:
            match = dict(match)
            match["name"] = label
            indices.append(match)

    return jsonify({"stocks": stocks, "indices": indices})


@stocks_bp.get("/stocks/search")
@jwt_required
def search_stocks():
    q = request.args.get("q", "")
    if not q:
        return jsonify([])
    try:
        r = requests.get(
            "https://query1.finance.yahoo.com/v1/finance/search",
            params={"q": q, "lang": "en-US", "region": "IN", "quotesCount": 8},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5,
        )
        if r.ok:
            quotes = r.json().get("quotes", [])
            return jsonify([
                {"symbol": q["symbol"], "name": q.get("longname") or q.get("shortname", "")}
                for q in quotes if q.get("symbol")
            ])
    except Exception:
        pass
    return jsonify([])
