"""Sales analytics, AI/rule-based insights and CSV export."""
import csv
import io
import json
import os

from flask import Blueprint, Response, jsonify, request

from auth import admin_required
from database import currency, low_threshold, query
from stock import low_stock_products

bp = Blueprint("reports", __name__, url_prefix="/api/admin/reports")


def _collect():
    s = query("""SELECT COUNT(*) AS sales_count, COALESCE(SUM(total),0) AS revenue,
                        COALESCE(SUM(CASE WHEN DATE(sale_date)=DATE('now','localtime') THEN total END),0) AS today,
                        COALESCE(SUM(CASE WHEN DATE(sale_date)=DATE('now','localtime','-1 day') THEN total END),0) AS yesterday
                 FROM sales""", one=True)
    items = query("SELECT COALESCE(SUM(quantity),0) AS n FROM sale_items", one=True)
    prod = query("SELECT COUNT(*) AS n, COALESCE(SUM(stock <= ?),0) AS low FROM products",
                 (low_threshold(),), one=True)
    top = query("""SELECT p.name, SUM(si.quantity) AS sold, SUM(si.quantity*si.price) AS revenue
                   FROM sale_items si JOIN products p ON p.product_id=si.product_id
                   GROUP BY p.product_id, p.name ORDER BY sold DESC LIMIT 5""")
    categories = query("""SELECT p.category, SUM(si.quantity*si.price) AS revenue
                          FROM sale_items si JOIN products p ON p.product_id=si.product_id
                          GROUP BY p.category ORDER BY revenue DESC LIMIT 8""")
    daily = query("""SELECT DATE(sale_date) AS day, COUNT(*) AS sales, SUM(total) AS revenue
                     FROM sales WHERE DATE(sale_date) >= DATE('now','localtime','-6 days')
                     GROUP BY DATE(sale_date) ORDER BY day""")
    recent = query("SELECT sale_id, total, sale_date FROM sales ORDER BY sale_id DESC LIMIT 10")
    return dict(sales_count=s["sales_count"], revenue=s["revenue"], today=s["today"], yesterday=s["yesterday"],
                items_sold=items["n"], products=prod["n"], low=prod["low"],
                top=top, categories=categories, daily=daily, recent=recent)


@bp.get("/summary")
@admin_required
def summary():
    return jsonify(_collect())


def _rule_insights(d, low):
    out = []
    if d["sales_count"] == 0:
        out.append("No sales yet. Scan a few products as a customer to see analytics here.")
    else:
        t, y = d["today"], d["yesterday"]
        if y > 0:
            out.append(f"Today's revenue is {(t - y) / y * 100:+.0f}% compared with yesterday.")
        elif t > 0:
            out.append("Today is the first day with sales - a great start.")
        if d["top"]:
            out.append(f"Best seller: {d['top'][0]['name']} ({int(d['top'][0]['sold'])} sold).")
        total = sum(c["revenue"] for c in d["categories"])
        if d["categories"] and total > 0:
            c = d["categories"][0]
            out.append(f"{c['category']} generates {c['revenue'] / total * 100:.0f}% of your revenue.")
    if low:
        out.append("Restock soon: " + ", ".join(f"{p['name']} ({p['stock']} left)" for p in low[:5]) + ".")
    else:
        out.append("All stock levels are healthy.")
    return out


def _ai_insights(d, low):
    from chatbot import ollama_generate
    facts = json.dumps({"currency": currency(), "low_stock_threshold": low_threshold(), "summary": d,
                        "low_or_empty_products": low}, default=str)
    text = ollama_generate(
        "You are a retail analytics assistant for a small cashierless store. Using ONLY the JSON facts, "
        "write 3 to 4 short, specific, actionable insights for the owner about sales and stock. One per line, "
        "no numbering, no markdown, English.", [{"role": "user", "content": facts}], 350)
    lines = [ln.strip(" -*\u2022\t") for ln in text.splitlines() if ln.strip()]
    return lines[:5]


@bp.get("/insights")
@admin_required
def insights():
    from chatbot import ollama_status, resolve_model
    d, low = _collect(), low_stock_products()
    ai_ready, reason = ollama_status()
    if request.args.get("ai") and ai_ready:
        try:
            return jsonify(insights=_ai_insights(d, low), source="ai", ai_ready=True, model=resolve_model()[0])
        except Exception as e:
            reason = str(e)[:160]    # fall back to the rule-based insights
    return jsonify(insights=_rule_insights(d, low), source="rules", ai_ready=ai_ready, reason=reason)


def _safe(text):
    """Prevent spreadsheet formula injection."""
    text = str(text)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@bp.get("/export.csv")
@admin_required
def export_csv():
    rows = query("""SELECT s.sale_id, s.sale_date, s.total,
                           GROUP_CONCAT(p.name || ' x' || si.quantity, '; ') AS items
                    FROM sales s JOIN sale_items si ON si.sale_id=s.sale_id
                    JOIN products p ON p.product_id=si.product_id
                    GROUP BY s.sale_id, s.sale_date, s.total ORDER BY s.sale_id DESC""")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Sale ID", "Date", "Total", "Items"])
    for r in rows:
        w.writerow([r["sale_id"], r["sale_date"], f"{r['total']:.2f}", _safe(r["items"])])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=sales_report.csv"})
