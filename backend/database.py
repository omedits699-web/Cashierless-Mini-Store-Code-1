"""SQLite database helpers (the database is a single file: database/store.db, created automatically).

No MySQL / XAMPP is needed - sqlite3 is built into Python.
"""
import os
import re
import sqlite3
from contextlib import contextmanager

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IntegrityError = sqlite3.IntegrityError


def db_path():
    p = os.getenv("DB_PATH") or os.path.join("database", "store.db")
    return p if os.path.isabs(p) else os.path.join(BASE_DIR, p)


def low_threshold():
    return int(os.getenv("LOW_STOCK_THRESHOLD", "5"))


def currency():
    return os.getenv("CURRENCY", "SR")


def _dict_row(cursor, row):
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


def get_connection():
    conn = sqlite3.connect(db_path(), timeout=15, isolation_level=None)  # autocommit; transactions are explicit
    conn.row_factory = _dict_row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def clean(row):
    """Make a row JSON friendly (floats are rounded to 2 decimals)."""
    if row is None:
        return None
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}


def query(sql, args=(), one=False):
    conn = get_connection()
    try:
        cur = conn.execute(sql, args)
        data = cur.fetchone() if one else cur.fetchall()
        return clean(data) if one else [clean(r) for r in data]
    finally:
        conn.close()


def execute(sql, args=()):
    conn = get_connection()
    try:
        return conn.execute(sql, args).lastrowid
    finally:
        conn.close()


@contextmanager
def transaction():
    """with transaction() as cur: ...  -> everything is saved together, rolled back on error."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.cursor()
        yield cur
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def init_db():
    """Create the database file, the tables (store.sql), the default admin and the sample products."""
    os.makedirs(os.path.dirname(db_path()), exist_ok=True)
    with open(os.path.join(BASE_DIR, "database", "store.sql"), encoding="utf-8") as f:
        script = re.sub(r"--.*", "", f.read())
    conn = get_connection()
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        for stmt in script.split(";"):
            if stmt.strip():
                conn.execute(stmt)
    finally:
        conn.close()

    if not query("SELECT 1 AS x FROM admins LIMIT 1", one=True):
        execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                (os.getenv("ADMIN_USERNAME", "admin"),
                 generate_password_hash(os.getenv("ADMIN_PASSWORD", "admin123"))))

    # Sample products are loaded only while the store has no products at all
    if not query("SELECT 1 AS x FROM products LIMIT 1", one=True):
        from seed_data import SEED_PRODUCTS
        with transaction() as cur:
            for barcode, name, category, price, stock in SEED_PRODUCTS:
                cur.execute("INSERT INTO products (barcode, name, category, price, stock) VALUES (?,?,?,?,?)",
                            (barcode, name, category, price, stock))
                cur.execute("INSERT INTO stock_log (product_id, change_qty, reason) VALUES (?,?,'new_product')",
                            (cur.lastrowid, stock))
    print("Database ready:", db_path())


if __name__ == "__main__":   # python backend/database.py  -> just create / check the database
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
    init_db()
