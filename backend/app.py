"""Cashierless Mini Store - Flask application.  Run:  python backend/app.py"""
import os
import secrets

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

from flask import Flask, jsonify, render_template, request, session  # noqa: E402

import admin, auth, basket, checkout, chatbot, languages, receipt, reports, stock, suggestions  # noqa: E402
from database import currency, init_db  # noqa: E402

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(24),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=1024 * 1024,
)

for module in (auth, admin, basket, checkout, receipt, stock, chatbot, suggestions, reports):
    app.register_blueprint(module.bp)


# ---------- security ----------
@app.before_request
def csrf_protect():
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or ""
        token = session.get("csrf") or ""
        if not token or not secrets.compare_digest(token.encode(), sent.encode()):
            if request.path.startswith("/api/"):
                return jsonify(error="err_csrf"), 400
            return "Session expired. Go back, refresh the page and try again.", 400


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


@app.context_processor
def inject_globals():
    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return session["csrf"]
    return dict(csrf_token=csrf_token, currency=currency())


# ---------- pages ----------
@app.get("/")
def home():
    return render_template("customer/index.html")


@app.get("/products")
def products_page():
    return render_template("customer/products.html")


@app.get("/api/languages")
def language_list():
    return jsonify(languages=languages.list_languages())


@app.get("/api/translations/<code>")
def translations(code):
    strings, status, resolved = languages.get_translations(code)
    rtl = status != "fallback" and resolved in languages.RTL
    return jsonify(strings=strings, status=status, code=resolved, dir="rtl" if rtl else "ltr")


@app.errorhandler(404)
def not_found(_):
    return (jsonify(error="err_not_found"), 404) if request.path.startswith("/api/") else ("Page not found", 404)


@app.errorhandler(500)
def server_error(_):
    return (jsonify(error="err_server"), 500) if request.path.startswith("/api/") else ("Server error", 500)


if __name__ == "__main__":
    init_db()
    app.run(debug=os.getenv("FLASK_DEBUG", "1") == "1")
