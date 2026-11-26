"""Customer ki digital basket: scan, remove, product lookup."""
from flask import Blueprint, jsonify, request, session

from database import execute, query
from detection import clean_barcode, is_duplicate

bp = Blueprint("basket", __name__, url_prefix="/api")


def current_session():
    sid = session.get("sid")
    if sid and query("SELECT 1 AS x FROM customer_sessions WHERE session_id=? AND status='active'",
                     (sid,), one=True):
        return sid
    sid = execute("INSERT INTO customer_sessions (status) VALUES ('active')")
    session["sid"] = sid
    return sid


def basket_data(sid):
    items = query("""SELECT p.product_id, p.name, b.quantity, p.price*b.quantity AS subtotal
                     FROM basket_items b JOIN products p ON p.product_id=b.product_id
                     WHERE b.session_id=? ORDER BY p.name""", (sid,))
    return {"items": items, "total": round(sum(i["subtotal"] for i in items), 2)}


@bp.get("/basket")
def get_basket():
    return jsonify(basket_data(current_session()))


@bp.post("/scan")
def scan():
    code = clean_barcode((request.get_json(silent=True) or {}).get("barcode"))
    sid = current_session()
    if not code:
        return jsonify(error="err_invalid_barcode", **basket_data(sid)), 400
    if is_duplicate(code):
        return jsonify(message="duplicate_scan", **basket_data(sid))
    p = query("SELECT product_id, name, stock FROM products WHERE barcode=?", (code,), one=True)
    if not p:
        return jsonify(error="err_not_found", **basket_data(sid)), 404
    row = query("SELECT quantity FROM basket_items WHERE session_id=? AND product_id=?",
                (sid, p["product_id"]), one=True)
    if p["stock"] <= (row["quantity"] if row else 0):
        return jsonify(error="err_out_of_stock", name=p["name"], **basket_data(sid)), 409
    execute("""INSERT INTO basket_items (session_id, product_id, quantity) VALUES (?,?,1)
               ON CONFLICT(session_id, product_id) DO UPDATE SET quantity=quantity+1""", (sid, p["product_id"]))
    return jsonify(message="msg_added", name=p["name"], **basket_data(sid))


@bp.post("/remove")
def remove():
    sid = current_session()
    pid = (request.get_json(silent=True) or {}).get("product_id")
    execute("UPDATE basket_items SET quantity=quantity-1 WHERE session_id=? AND product_id=?", (sid, pid))
    execute("DELETE FROM basket_items WHERE session_id=? AND quantity<=0", (sid,))
    return jsonify(basket_data(sid))


@bp.get("/product/<barcode>")
def product_lookup(barcode):
    """Public lookup (look up a product by barcode)."""
    code = clean_barcode(barcode)
    p = query("SELECT name, category, price, stock FROM products WHERE barcode=?", (code,), one=True) if code else None
    return (jsonify(p), 200) if p else (jsonify(error="err_not_found"), 404)
