from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required
from models.db import query_all, query_one, execute
from decimal import Decimal
import datetime

def _clean(r):
    """Convert Decimal and date types to JSON-safe values."""
    out = {}
    for k, v in r.items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif isinstance(v, (datetime.date, datetime.datetime)):
            out[k] = str(v)[:10]
        else:
            out[k] = v
    return out

budget_bp = Blueprint("budget", __name__, url_prefix="/api")

@budget_bp.get("/budget/summary")
@jwt_required
def get_summary():
    uid = g.current_user["id"]
    month = request.args.get("month")  # YYYY-MM
    if not month:
        from datetime import date
        month = date.today().strftime("%Y-%m")
    rows = query_all(
        "SELECT * FROM budget_entries WHERE user_id=%s AND DATE_FORMAT(entry_date,'%%Y-%%m')=%s ORDER BY entry_date DESC",
        (uid, month)
    )
    income  = sum(float(r["amount"]) for r in rows if r["type"]=="income")
    expense = sum(float(r["amount"]) for r in rows if r["type"]=="expense")
    cats = {}
    for r in rows:
        if r["type"]=="expense":
            cats[r["category"]] = cats.get(r["category"],0) + float(r["amount"])
    return jsonify({
        "month": month,
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "entries": [_clean(r) for r in rows],
        "by_category": [{"category":k,"amount":round(v,2)} for k,v in sorted(cats.items(),key=lambda x:-x[1])],
    })

@budget_bp.post("/budget")
@jwt_required
def add_entry():
    uid  = g.current_user["id"]
    data = request.get_json() or {}
    typ  = data.get("type","expense")
    cat  = data.get("category","Other")
    amt  = float(data.get("amount",0))
    note = data.get("note","")
    dt   = data.get("date")
    if not dt:
        from datetime import date
        dt = date.today().isoformat()
    if amt <= 0:
        return jsonify({"message":"Amount must be positive"}), 400
    execute("INSERT INTO budget_entries (user_id,type,category,amount,note,entry_date) VALUES (%s,%s,%s,%s,%s,%s)",
            (uid,typ,cat,amt,note,dt))
    return jsonify({"message":"Added"})

@budget_bp.delete("/budget/<int:eid>")
@jwt_required
def delete_entry(eid):
    uid = g.current_user["id"]
    execute("DELETE FROM budget_entries WHERE id=%s AND user_id=%s", (eid, uid))
    return jsonify({"message":"Deleted"})

@budget_bp.get("/budget/months")
@jwt_required
def get_months():
    uid = g.current_user["id"]
    rows = query_all(
        "SELECT DISTINCT DATE_FORMAT(entry_date,'%%Y-%%m') as month FROM budget_entries WHERE user_id=%s ORDER BY month DESC",
        (uid,)
    )
    return jsonify([r["month"] for r in rows])