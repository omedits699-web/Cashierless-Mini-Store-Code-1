"""Admin login/logout, password hash check and brute-force lock."""
import secrets
import time
from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, session
from werkzeug.security import check_password_hash

from database import query

bp = Blueprint("auth", __name__)
MAX_FAILS, LOCK_SECONDS = 5, 300
_fails = {}  # ip -> [failed attempts, lock expiry time]


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            if request.path.startswith("/api/"):
                return jsonify(error="err_need_login"), 401
            return redirect("/admin/login")
        return f(*args, **kwargs)
    return wrapper


@bp.route("/admin/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        ip = request.remote_addr or "?"
        rec = _fails.get(ip, [0, 0])
        if rec[1] > time.time():
            error = "Too many failed attempts. Please try again in a few minutes."
        else:
            username = (request.form.get("username") or "").strip()[:50]
            password = request.form.get("password") or ""
            admin = query("SELECT admin_id, password_hash FROM admins WHERE username=?",
                          (username,), one=True)
            if admin and check_password_hash(admin["password_hash"], password):
                _fails.pop(ip, None)
                session.clear()
                session["csrf"] = secrets.token_hex(16)
                session["admin_id"] = admin["admin_id"]
                return redirect("/admin")
            rec[0] += 1
            if rec[0] >= MAX_FAILS:
                rec = [0, time.time() + LOCK_SECONDS]
            _fails[ip] = rec
            error = "Wrong username or password."
    return render_template("admin/login.html", error=error)


@bp.get("/admin/logout")
def logout():
    session.clear()
    return redirect("/admin/login")
