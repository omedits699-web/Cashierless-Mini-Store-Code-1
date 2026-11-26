"""Admin dashboard pages and product management (search, edit, delete)."""
from flask import Blueprint, jsonify, render_template, request

from auth import admin_required
from database import IntegrityError, execute, low_threshold, transaction
from suggestions import search_products

bp = Blueprint("admin", __name__)


@bp.get("/admin")
@admin_required
def dashboard_page():
    return render_template("admin/dashboard.html")


@bp.get("/admin/stock")
@admin_required
def stock_page():
    return render_template("admin/stock.html")


@bp.get("/admin/products")
@admin_required
def products_page():
    return render_template("admin/products.html")


@bp.get("/api/admin/products")
@admin_required
def list_products():
    return jsonify(products=search_products(request.args.get("q", ""), request.args.get("category", ""),
                                            request.args.get("status", ""), include_barcode=True),
                   low=low_threshold())


@bp.put("/api/admin/products/<int:pid>")
@admin_required
def update_product(pid):
    d = request.get_json(silent=True) or {}
    name = str(d.get("name") or "").strip()[:150]
    category = str(d.get("category") or "").strip()[:60] or "General"
    try:
        price = round(float(d.get("price")), 2)
    except (TypeError, ValueError):
        price = -1
    if not name or not 0 <= price <= 1000000:
        return jsonify(error="err_invalid_product"), 400
    execute("UPDATE products SET name=?, category=?, price=? WHERE product_id=?",
            (name, category, price, pid))
    return jsonify(message="msg_product_updated")


@bp.delete("/api/admin/products/<int:pid>")
@admin_required
def delete_product(pid):
    try:
        with transaction() as cur:
            cur.execute("DELETE FROM basket_items WHERE product_id=?", (pid,))
            cur.execute("DELETE FROM stock_log WHERE product_id=?", (pid,))
            cur.execute("DELETE FROM products WHERE product_id=?", (pid,))
    except IntegrityError:  # sale history maujood hai
        return jsonify(error="err_product_has_sales"), 409
    return jsonify(message="msg_product_deleted")
