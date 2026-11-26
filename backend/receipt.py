"""Digital receipt page (print ke saath)."""
from flask import Blueprint, render_template, session

from database import query

bp = Blueprint("receipt", __name__)


@bp.get("/receipt/<int:sale_id>")
def show(sale_id):
    # Only the customer who made the sale (or an admin) can open a receipt
    if not session.get("admin_id") and sale_id not in session.get("my_sales", []):
        return "Receipt not found", 404
    sale = query("SELECT sale_id, total, sale_date FROM sales WHERE sale_id=?", (sale_id,), one=True)
    if not sale:
        return "Receipt not found", 404
    items = query("""SELECT p.name, si.quantity, si.price FROM sale_items si
                     JOIN products p ON p.product_id=si.product_id WHERE si.sale_id=?""", (sale_id,))
    payment = query("SELECT method, amount, status FROM payments WHERE sale_id=?", (sale_id,), one=True)
    return render_template("customer/receipt.html", sale=sale, items=items, payment=payment)
