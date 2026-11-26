"""Barcode validation and duplicate-scan filter."""
import re
import time

from flask import session

DUPLICATE_SECONDS = 1.5


def clean_barcode(raw):
    """Return the cleaned barcode, or None if it is invalid."""
    code = str(raw or "").strip()
    return code if re.fullmatch(r"[A-Za-z0-9\-]{4,32}", code) else None


def is_duplicate(code, key="last_scan", seconds=DUPLICATE_SECONDS):
    """True if the same barcode arrives again within a few seconds."""
    now = time.time()
    last = session.get(key) or {}
    if last.get("code") == code and now - last.get("t", 0) < seconds:
        return True
    session[key] = {"code": code, "t": now}
    return False
