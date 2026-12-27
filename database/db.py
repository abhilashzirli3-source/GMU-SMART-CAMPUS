
import sqlite3
import os
from pathlib import Path
from werkzeug.security import generate_password_hash

DATABASE_PATH = Path(__file__).resolve().parent / "gmu_smart_campus.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    # STUDENTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_number TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT,
            semester INTEGER
        )
    """)

    # NOTICES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(notices)")
    columns = [column["name"] for column in cursor.fetchall()]

    if "event_date" not in columns:
        cursor.execute("ALTER TABLE notices ADD COLUMN event_date TEXT")

    # NOTES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # MARKS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_number TEXT NOT NULL,
            semester INTEGER NOT NULL,
            subject TEXT NOT NULL,
            internal_marks REAL DEFAULT 0,
            external_marks REAL DEFAULT 0,
            maximum_marks REAL DEFAULT 100,
            UNIQUE(register_number, semester, subject)
        )
    """)

    # FACULTY TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # CREATE / UPDATE FACULTY ACCOUNT FROM ENVIRONMENT
    faculty_id = os.environ.get("FACULTY_ID")
    faculty_name = os.environ.get("FACULTY_NAME")
    faculty_password = os.environ.get("FACULTY_PASSWORD")

    if faculty_id and faculty_name and faculty_password:
        password_hash = generate_password_hash(faculty_password)

        cursor.execute("""
            INSERT INTO faculty
                (faculty_id, name, password_hash, is_active)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(faculty_id)
            DO UPDATE SET
                name = excluded.name,
                password_hash = excluded.password_hash,
                is_active = 1
        """, (faculty_id, faculty_name, password_hash))

        print("Faculty account initialized successfully.")

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")
