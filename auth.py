import sqlite3
from functools import wraps
from flask import session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_connection


def create_admin(admin_id, name, password):
    con = get_connection()
    con.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    con.execute("""
        INSERT INTO admins (admin_id, name, password_hash)
        VALUES (?, ?, ?)
    """, (admin_id, name, generate_password_hash(password)))
    con.commit()
    con.close()


def login_user(username, password):
    con = get_connection()

    admin = con.execute(
        "SELECT * FROM admins WHERE admin_id = ?", (username,)
    ).fetchone()

    if admin and check_password_hash(admin["password_hash"], password):
        session.clear()
        session["user_id"] = admin["id"]
        session["username"] = admin["admin_id"]
        session["role"] = "admin"
        con.close()
        return "admin"

    faculty = con.execute(
        "SELECT * FROM faculty WHERE faculty_id = ? AND is_active = 1",
        (username,)
    ).fetchone()

    con.close()

    if faculty and check_password_hash(faculty["password_hash"], password):
        session.clear()
        session["user_id"] = faculty["id"]
        session["username"] = faculty["faculty_id"]
        session["role"] = "faculty"
        return "faculty"

    return None


def role_required(role):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in with the correct account.")
                return redirect(url_for("home"))
            return function(*args, **kwargs)
        return wrapper
    return decorator
