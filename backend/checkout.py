"""Payment + checkout: payment page (method, amount, 4-digit PIN), then sale, sale items, payment record
and stock update - all in a single transaction.

DEMO payment: the PIN is only checked for format (4 digits) and is never saved or logged.
"""
import re

from flask import Blueprint, jsonify, render_template, request, session

from basket import current_session
from database import transaction
from stock import adjust_stock

bp = Blueprint("checkout", __name__)

# Payment methods commonly used in Saudi Arabia (key -> name shown to the customer and saved on the receipt)
METHODS = {"mada": "mada", "visa": "Visa", "mastercard": "Mastercard", "stcpay": "STC Pay", "applepay": "Apple Pay"}
METHOD_ICONS = {"mada": "💳", "visa": "💳", "mastercard": "💳", "stcpay": "📱", "applepay": "📱"}


class CheckoutError(Exception):
    def __init__(self, key, name="", total=0):
        super().__init__(key)
        self.key, self.name, self.total = key, name, total


@bp.get("/payment")
def payment_page():
    return render_template("customer/payment.html", methods=METHODS, icons=METHOD_ICONS)


@bp.post("/api/pay")
def pay():
    d = request.get_json(silent=True) or {}
    pin = str(d.get("pin") or "")
    method = METHODS.get(str(d.get("method") or ""))
    try:
        amount = round(float(str(d.get("amount")).replace(",", ".").strip()), 2)
    except (TypeError, ValueError):
        amount = -1
    sid = current_session()
    try:
        if not method:
            raise CheckoutError("err_method_invalid")
        if not re.fullmatch(r"\d{4}", pin):
            raise CheckoutError("err_pin_invalid")
        with transaction() as cur:
            cur.execute("""SELECT b.product_id, b.quantity, p.price, p.stock, p.name
                           FROM basket_items b JOIN products p ON p.product_id=b.product_id
                           WHERE b.session_id=?""", (sid,))
            items = cur.fetchall()
            if not items:
                raise CheckoutError("err_basket_empty")
            for i in items:
                if i["stock"] < i["quantity"]:
                    raise CheckoutError("err_insufficient", i["name"])
            total = round(sum(i["price"] * i["quantity"] for i in items), 2)
            if abs(amount - total) > 0.001:           # the customer must pay exactly the basket total
                raise CheckoutError("err_amount_mismatch", total=total)
            cur.execute("INSERT INTO sales (session_id, total) VALUES (?,?)", (sid, total))
            sale_id = cur.lastrowid
            for i in items:
                cur.execute("""INSERT INTO sale_items (sale_id, product_id, quantity, price)
                               VALUES (?,?,?,?)""", (sale_id, i["product_id"], i["quantity"], i["price"]))
                adjust_stock(cur, i["product_id"], -i["quantity"], "sale")
            cur.execute("INSERT INTO payments (sale_id, method, amount, status) VALUES (?,?,?,'paid')",
                        (sale_id, method, total))
            cur.execute("DELETE FROM basket_items WHERE session_id=?", (sid,))
            cur.execute("UPDATE customer_sessions SET status='completed' WHERE session_id=?", (sid,))
    except CheckoutError as e:
        status = 400 if e.key in ("err_pin_invalid", "err_amount_mismatch", "err_method_invalid") else 409
        return jsonify(error=e.key, name=e.name, total=e.total), status
    session.pop("sid", None)
    session["my_sales"] = (session.get("my_sales", []) + [sale_id])[-20:]
    return jsonify(sale_id=sale_id)
