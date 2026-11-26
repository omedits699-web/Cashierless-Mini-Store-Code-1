"""Stock management: scan, add pieces, register new products, low-stock alerts, stock log."""
from flask import Blueprint, jsonify, request, session

from auth import admin_required
from database import IntegrityError, low_threshold, query, transaction
from detection import clean_barcode

bp = Blueprint("stock", __name__, url_prefix="/api/admin/stock")


def adjust_stock(cur, product_id, delta, reason, admin_id=None):
    """Change stock and write a stock_log record (uses the caller's cursor)."""
    cur.execute("UPDATE products SET stock = stock + ? WHERE product_id = ?", (delta, product_id))
    cur.execute("INSERT INTO stock_log (product_id, change_qty, reason, admin_id) VALUES (?,?,?,?)",
                (product_id, delta, reason, admin_id))


def low_stock_products():
    return query("SELECT product_id, name, stock FROM products WHERE stock <= ? ORDER BY stock, name",
                 (low_threshold(),))


@bp.post("/scan")
@admin_required
def scan():
    code = clean_barcode((request.get_json(silent=True) or {}).get("barcode"))
    if not code:
        return jsonify(error="err_invalid_barcode"), 400
    p = query("SELECT product_id, barcode, name, category, price, stock FROM products WHERE barcode=?",
              (code,), one=True)
    return jsonify(barcode=code, product=p)


@bp.post("/add")
@admin_required
def add():
    d = request.get_json(silent=True) or {}
    code = clean_barcode(d.get("barcode"))
    if not code:
        return jsonify(error="err_invalid_barcode"), 400
    try:
        qty = int(d.get("quantity"))
    except (TypeError, ValueError):
        qty = 0
    if not 1 <= qty <= 100000:
        return jsonify(error="err_invalid_qty"), 400

    admin_id = session.get("admin_id")
    p = query("SELECT product_id, name FROM products WHERE barcode=?", (code,), one=True)
    if p:  # existing product: just add pieces
        with transaction() as cur:
            adjust_stock(cur, p["product_id"], qty, "restock", admin_id)
        return jsonify(message="msg_stock_added", name=p["name"], qty=qty)

    name = str(d.get("name") or "").strip()[:150]
    category = str(d.get("category") or "").strip()[:60] or "General"
    try:
        price = round(float(d.get("price")), 2)
    except (TypeError, ValueError):
        price = -1
    if not name or not 0 <= price <= 1000000:
        return jsonify(error="err_invalid_product"), 400
    try:
        with transaction() as cur:
            cur.execute("INSERT INTO products (barcode, name, category, price, stock) VALUES (?,?,?,?,0)",
                        (code, name, category, price))
            adjust_stock(cur, cur.lastrowid, qty, "new_product", admin_id)
    except IntegrityError:
        return jsonify(error="err_invalid_product"), 409
    return jsonify(message="msg_product_registered", name=name, qty=qty)


@bp.get("/low")
@admin_required
def low():
    return jsonify(products=low_stock_products(), threshold=low_threshold())


@bp.get("/log")
@admin_required
def log():
    rows = query("""SELECT l.created_at, p.name, l.change_qty, l.reason, a.username AS admin
                    FROM stock_log l JOIN products p ON p.product_id=l.product_id
                    LEFT JOIN admins a ON a.admin_id=l.admin_id
                    ORDER BY l.log_id DESC LIMIT 15""")
    return jsonify(log=rows)
