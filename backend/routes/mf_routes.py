import requests
from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required

mf_bp = Blueprint("mf", __name__, url_prefix="/api")

TOP_FUNDS = [
    ("119551","Mirae Asset Large Cap Fund"),
    ("120503","Axis Bluechip Fund"),
    ("118989","SBI Small Cap Fund"),
    ("125497","Parag Parikh Flexi Cap Fund"),
    ("119598","HDFC Mid-Cap Opportunities Fund"),
    ("120716","Kotak Emerging Equity Fund"),
    ("118825","ICICI Pru Technology Fund"),
    ("118701","Nippon India Small Cap Fund"),
    ("120505","Axis Long Term Equity Fund"),
    ("118834","SBI Bluechip Fund"),
]

def _mf_data(code, name):
    try:
        r = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=8)
        if not r.ok:
            return None
        d = r.json()
        meta = d.get("meta",{})
        data = d.get("data",[])
        if not data:
            return None
        latest = data[0]
        prev   = data[1] if len(data)>1 else data[0]
        nav    = float(latest["nav"])
        prev_nav = float(prev["nav"])
        history = [{"date":e["date"],"nav":float(e["nav"])} for e in reversed(data[:30])]
        return {
            "code": code,
            "name": meta.get("scheme_name") or name,
            "category": meta.get("scheme_category",""),
            "nav": round(nav,4),
            "prev_nav": round(prev_nav,4),
            "change": round(nav-prev_nav,4),
            "change_pct": round(((nav-prev_nav)/max(prev_nav,0.01))*100,2),
            "date": latest["date"],
            "history": history,
        }
    except Exception as e:
        print(f"[mf] {code}: {e}")
        return None

@mf_bp.get("/mutualfunds")
@jwt_required
def get_mf():
    results = []
    for code, name in TOP_FUNDS:
        d = _mf_data(code, name)
        if d:
            results.append(d)
    return jsonify(results)

@mf_bp.get("/mutualfunds/search")
@jwt_required
def search_mf():
    q = request.args.get("q","").lower()
    if not q or len(q)<2:
        return jsonify([])
    try:
        r = requests.get("https://api.mfapi.in/mf/search", params={"q":q}, timeout=8)
        if r.ok:
            results = r.json()[:10]
            return jsonify([{"code":str(f["schemeCode"]),"name":f["schemeName"]} for f in results])
    except Exception:
        pass
    return jsonify([])

@mf_bp.get("/mutualfunds/<code>")
@jwt_required
def get_mf_detail(code):
    d = _mf_data(code, "")
    if d:
        return jsonify(d)
    return jsonify({"message":"Not found"}), 404