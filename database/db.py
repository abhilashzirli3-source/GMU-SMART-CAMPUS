
import sqlite3
from pathlib import Path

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

    # FACULTY ACCOUNTS TABLE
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

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table'
    """)

    print("Database tables:")
    for table in cursor.fetchall():
        print("-", table["name"])

    # SAMPLE STUDENT
    cursor.execute("""
        INSERT INTO students
        (register_number, name, department, semester)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(register_number) DO NOTHING
    """, ("DEMO-2026-001", "Sample Student", "CSBS", 1))

    # SAMPLE MARKS
    sample_marks = [
        ("DEMO-2026-001", 1, "Engineering Mathematics", 18, 65, 100),
        ("DEMO-2026-001", 1, "Programming in C", 20, 70, 100),
        ("DEMO-2026-001", 1, "Digital Logic", 19, 68, 100)
    ]

    for mark in sample_marks:
        cursor.execute("""
            SELECT id FROM marks
            WHERE register_number = ?
            AND semester = ?
            AND subject = ?
        """, (mark[0], mark[1], mark[2]))

        if cursor.fetchone() is None:
            cursor.execute("""
                INSERT INTO marks
                (register_number, semester, subject,
                 internal_marks, external_marks, maximum_marks)
                VALUES (?, ?, ?, ?, ?, ?)
            """, mark)

    connection.commit()
    connection.close()

    print("Database initialized successfully.")
