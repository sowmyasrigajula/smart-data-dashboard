import requests
from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required

currency_bp = Blueprint("currency", __name__, url_prefix="/api")

POPULAR = ["USD","EUR","GBP","JPY","AUD","CAD","CHF","CNY","SGD","AED",
           "SAR","HKD","NZD","SEK","NOK","MXN","BRL","ZAR","THB","MYR"]

def _get_rates(base="inr"):
    try:
        url = f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/{base.lower()}.json"
        r = requests.get(url, timeout=8)
        if r.ok:
            return r.json().get(base.lower(), {})
    except Exception:
        pass
    return {}

@currency_bp.get("/currency/rates")
@jwt_required
def get_rates():
    base = request.args.get("base","INR").upper()
    rates = _get_rates(base.lower())
    if not rates:
        return jsonify({"message":"Failed to fetch rates"}), 502
    filtered = {k.upper():round(v,6) for k,v in rates.items()
                if k.upper() in POPULAR or k.upper()=="INR"}
    return jsonify({"base": base, "rates": filtered, "all": {k.upper():round(v,6) for k,v in rates.items()}})

@currency_bp.get("/currency/convert")
@jwt_required
def convert():
    frm  = request.args.get("from","USD").lower()
    to   = request.args.get("to","INR").lower()
    amt  = float(request.args.get("amount","1") or 1)
    rates = _get_rates(frm)
    rate = rates.get(to)
    if rate is None:
        return jsonify({"message":"Currency not found"}), 404
    return jsonify({
        "from": frm.upper(), "to": to.upper(),
        "amount": amt, "rate": round(rate,6),
        "result": round(amt * rate, 4),
    })

@currency_bp.get("/currency/list")
@jwt_required
def list_currencies():
    try:
        r = requests.get("https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies.json", timeout=8)
        if r.ok:
            data = r.json()
            return jsonify([{"code":k.upper(),"name":v} for k,v in data.items()])
    except Exception:
        pass
    return jsonify([])