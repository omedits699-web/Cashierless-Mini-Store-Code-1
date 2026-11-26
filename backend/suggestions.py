"""Product search/filter and suggestions."""
from flask import Blueprint, jsonify, request, session

from database import low_threshold, query

bp = Blueprint("suggestions", __name__, url_prefix="/api")
COLS = "product_id, name, category, price, stock"


def search_products(q="", category="", status="", include_barcode=False, limit=200):
    sql = f"SELECT {COLS}{', barcode' if include_barcode else ''} FROM products WHERE 1=1"
    args = []
    q = (q or "").strip()[:60]
    if q:
        sql += " AND (name LIKE ? OR barcode LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    if category:
        sql += " AND category=?"
        args.append(category[:60])
    if status == "in":
        sql += " AND stock > 0"
    elif status == "low":
        sql += " AND stock > 0 AND stock <= ?"
        args.append(low_threshold())
    elif status == "out":
        sql += " AND stock = 0"
    sql += " ORDER BY name LIMIT ?"
    args.append(limit)
    return query(sql, tuple(args))


def popular_products(limit=4, exclude=()):
    sql = f"""SELECT p.product_id, p.name, p.category, p.price, p.stock
              FROM products p LEFT JOIN sale_items si ON si.product_id=p.product_id
              WHERE p.stock > 0"""
    args = []
    if exclude:
        sql += " AND p.product_id NOT IN (" + ",".join(["?"] * len(exclude)) + ")"
        args += list(exclude)
    sql += " GROUP BY p.product_id ORDER BY COALESCE(SUM(si.quantity),0) DESC, p.name LIMIT ?"
    args.append(limit)
    return query(sql, tuple(args))


def similar_products(product_id, limit=4):
    p = query("SELECT category FROM products WHERE product_id=?", (product_id,), one=True)
    rows = []
    if p:
        rows = query(f"""SELECT {COLS} FROM products WHERE stock > 0 AND product_id <> ? AND category=?
                         ORDER BY stock DESC LIMIT ?""", (product_id, p["category"], limit))
    return rows or popular_products(limit, exclude=(product_id,))


def basket_suggestions(sid, limit=4):
    items = query("""SELECT p.product_id, p.category FROM basket_items b
                     JOIN products p ON p.product_id=b.product_id WHERE b.session_id=?""", (sid,)) if sid else []
    if not items:
        return popular_products(limit)
    ids = [i["product_id"] for i in items]
    cats = list({i["category"] for i in items})
    rows = query(f"""SELECT {COLS} FROM products WHERE stock > 0
                     AND category IN ({','.join(['?'] * len(cats))})
                     AND product_id NOT IN ({','.join(['?'] * len(ids))})
                     ORDER BY stock DESC LIMIT ?""", tuple(cats + ids + [limit]))
    if len(rows) < limit:
        have = ids + [r["product_id"] for r in rows]
        rows += popular_products(limit - len(rows), exclude=have)
    return rows


@bp.get("/suggestions")
def suggestions():
    return jsonify(suggestions=basket_suggestions(session.get("sid")))


@bp.get("/products")
def products():
    return jsonify(products=search_products(request.args.get("q", ""), request.args.get("category", ""),
                                            request.args.get("status", "")), low=low_threshold())


@bp.get("/categories")
def categories():
    rows = query("SELECT DISTINCT category FROM products ORDER BY category")
    return jsonify(categories=[r["category"] for r in rows])
