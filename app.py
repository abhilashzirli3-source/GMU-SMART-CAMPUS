
import os
import sqlite3
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)
from werkzeug.security import check_password_hash

from database.db import initialize_database, get_connection


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "gmu-smart-campus-development-key-change-before-deployment"
)

initialize_database()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_faculty_tables():
    con = get_connection()

    con.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_number TEXT NOT NULL,
            subject TEXT NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            UNIQUE(register_number, subject, attendance_date)
        )
    """)

    con.commit()
    con.close()


initialize_faculty_tables()


# --------------------------------------------------
# FACULTY LOGIN PROTECTION
# --------------------------------------------------

def faculty_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "faculty_id" not in session:
            flash("Please log in as faculty first.")
            return redirect(url_for("faculty_login"))

        return function(*args, **kwargs)

    return wrapper


# --------------------------------------------------
# STUDENT PORTAL HOME AND LOGIN
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not username or not password:
        return render_template(
            "login.html",
            error="Please enter your login details."
        )

    # Existing student login flow retained.
    # This is not yet real student authentication.
    return redirect(url_for("dashboard"))


# --------------------------------------------------
# MAIN STUDENT DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():
    con = get_connection()

    student_count = con.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    notices = con.execute("""
        SELECT title, category, description, event_date
        FROM notices
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    notes_count = con.execute(
        "SELECT COUNT(*) FROM notes"
    ).fetchone()[0]

    marks_count = con.execute(
        "SELECT COUNT(*) FROM marks"
    ).fetchone()[0]

    con.close()

    return render_template(
        "dashboard.html",
        student_count=student_count,
        notices=notices,
        notes_count=notes_count,
        marks_count=marks_count
    )


# --------------------------------------------------
# STUDENT MANAGEMENT
# Faculty access required
# --------------------------------------------------

@app.route("/students")
@faculty_required
def students():
    con = get_connection()

    student_list = con.execute("""
        SELECT *
        FROM students
        ORDER BY id DESC
    """).fetchall()

    con.close()

    return render_template(
        "students.html",
        students=student_list
    )


@app.route("/add-student", methods=["POST"])
@faculty_required
def add_student():
    name = request.form.get("name", "").strip()
    reg = request.form.get("register_number", "").strip()
    department = request.form.get("department", "").strip()
    semester = request.form.get("semester", "").strip()

    if not all([name, reg, department, semester]):
        flash("Please fill in all student details.")
        return redirect(url_for("students"))

    try:
        semester = int(semester)

        if not 1 <= semester <= 8:
            raise ValueError

    except ValueError:
        flash("Enter a valid semester between 1 and 8.")
        return redirect(url_for("students"))

    con = get_connection()

    try:
        con.execute("""
            INSERT INTO students
            (register_number, name, department, semester)
            VALUES (?, ?, ?, ?)
        """, (reg, name, department, semester))

        con.commit()
        flash("Student added successfully!")

    except sqlite3.IntegrityError:
        flash("Register number already exists.")

    finally:
        con.close()

    return redirect(url_for("students"))


@app.route("/edit-student/<int:student_id>", methods=["GET", "POST"])
@faculty_required
def edit_student(student_id):
    con = get_connection()

    student = con.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:
        con.close()
        flash("Student not found.")
        return redirect(url_for("students"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        reg = request.form.get("register_number", "").strip()
        department = request.form.get("department", "").strip()

        try:
            semester = int(request.form.get("semester", ""))

            if not 1 <= semester <= 8:
                raise ValueError

        except ValueError:
            con.close()
            flash("Invalid semester.")
            return redirect(
                url_for("edit_student", student_id=student_id)
            )

        if not all([name, reg, department]):
            con.close()
            flash("Complete all fields.")
            return redirect(
                url_for("edit_student", student_id=student_id)
            )

        try:
            old_reg = student["register_number"]

            con.execute("""
                UPDATE students
                SET register_number = ?,
                    name = ?,
                    department = ?,
                    semester = ?
                WHERE id = ?
            """, (reg, name, department, semester, student_id))

            if reg != old_reg:
                con.execute("""
                    UPDATE marks
                    SET register_number = ?
                    WHERE register_number = ?
                """, (reg, old_reg))

                con.execute("""
                    UPDATE attendance
                    SET register_number = ?
                    WHERE register_number = ?
                """, (reg, old_reg))

            con.commit()
            con.close()

            flash("Student updated successfully!")
            return redirect(url_for("students"))

        except sqlite3.IntegrityError:
            con.rollback()
            con.close()

            flash("Register number already exists.")
            return redirect(
                url_for("edit_student", student_id=student_id)
            )

    con.close()

    return render_template(
        "edit_student.html",
        student=student
    )


@app.route("/delete-student/<int:student_id>", methods=["POST"])
@faculty_required
def delete_student(student_id):
    con = get_connection()

    student = con.execute("""
        SELECT register_number
        FROM students
        WHERE id = ?
    """, (student_id,)).fetchone()

    if student:
        reg = student["register_number"]

        con.execute(
            "DELETE FROM marks WHERE register_number = ?",
            (reg,)
        )

        con.execute(
            "DELETE FROM attendance WHERE register_number = ?",
            (reg,)
        )

        con.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,)
        )

        con.commit()
        flash("Student deleted successfully.")

    else:
        flash("Student not found.")

    con.close()

    return redirect(url_for("students"))


# --------------------------------------------------
# MARKS MANAGEMENT
# --------------------------------------------------

@app.route("/marks")
@faculty_required
def marks():
    con = get_connection()

    student_list = con.execute("""
        SELECT *
        FROM students
        ORDER BY name
    """).fetchall()

    mark_list = con.execute("""
        SELECT *
        FROM marks
        ORDER BY register_number, semester, subject
    """).fetchall()

    con.close()

    return render_template(
        "marks.html",
        students=student_list,
        marks=mark_list
    )


@app.route("/add-marks", methods=["POST"])
@faculty_required
def add_marks():
    reg = request.form.get("register_number", "").strip()
    subject = request.form.get("subject", "").strip()

    try:
        semester = int(request.form.get("semester", ""))
        internal = float(request.form.get("internal_marks", ""))
        external = float(request.form.get("external_marks", ""))
        maximum = float(request.form.get("maximum_marks", ""))

        if (
            not 1 <= semester <= 8
            or maximum <= 0
            or internal < 0
            or external < 0
            or internal + external > maximum
        ):
            raise ValueError

    except ValueError:
        flash("Invalid marks. Check all values.")
        return redirect(url_for("marks"))

    if not reg or not subject:
        flash("Complete all marks fields.")
        return redirect(url_for("marks"))

    con = get_connection()

    student = con.execute("""
        SELECT id
        FROM students
        WHERE register_number = ?
    """, (reg,)).fetchone()

    if not student:
        con.close()
        flash("Student not found.")
        return redirect(url_for("marks"))

    try:
        existing = con.execute("""
            SELECT id
            FROM marks
            WHERE register_number = ?
              AND semester = ?
              AND subject = ?
        """, (reg, semester, subject)).fetchone()

        if existing:
            con.execute("""
                UPDATE marks
                SET internal_marks = ?,
                    external_marks = ?,
                    maximum_marks = ?
                WHERE id = ?
            """, (
                internal,
                external,
                maximum,
                existing["id"]
            ))

            flash("Marks updated successfully!")

        else:
            con.execute("""
                INSERT INTO marks
                (
                    register_number,
                    semester,
                    subject,
                    internal_marks,
                    external_marks,
                    maximum_marks
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                reg,
                semester,
                subject,
                internal,
                external,
                maximum
            ))

            flash("Marks saved successfully!")

        con.commit()

    except sqlite3.Error:
        con.rollback()
        flash("Could not save marks.")

    finally:
        con.close()

    return redirect(url_for("marks"))


# --------------------------------------------------
# STUDY NOTES
# --------------------------------------------------

@app.route("/notes")
@faculty_required
def notes():
    con = get_connection()

    saved_notes = con.execute("""
        SELECT *
        FROM notes
        ORDER BY id DESC
    """).fetchall()

    con.close()

    return render_template(
        "notes.html",
        notes=saved_notes
    )


@app.route("/add-note", methods=["POST"])
@faculty_required
def add_note():
    title = request.form.get("title", "").strip()
    subject = request.form.get("subject", "").strip()
    content = request.form.get("content", "").strip()

    if not all([title, subject, content]):
        flash("Complete all note fields.")
        return redirect(url_for("notes"))

    con = get_connection()

    con.execute("""
        INSERT INTO notes (title, subject, content)
        VALUES (?, ?, ?)
    """, (title, subject, content))

    con.commit()
    con.close()

    flash("Study notes saved!")

    return redirect(url_for("notes"))


@app.route("/delete-note/<int:note_id>", methods=["POST"])
@faculty_required
def delete_note(note_id):
    con = get_connection()

    con.execute(
        "DELETE FROM notes WHERE id = ?",
        (note_id,)
    )

    con.commit()
    con.close()

    flash("Note deleted.")

    return redirect(url_for("notes"))


# --------------------------------------------------
# CAMPUS NOTICES
# --------------------------------------------------

@app.route("/notices")
@faculty_required
def notices():
    con = get_connection()

    notice_list = con.execute("""
        SELECT *
        FROM notices
        ORDER BY id DESC
    """).fetchall()

    con.close()

    return render_template(
        "notices.html",
        notices=notice_list
    )


@app.route("/add-notice", methods=["POST"])
@faculty_required
def add_notice():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    event_date = request.form.get("event_date", "").strip()

    if not all([title, category, description]):
        flash("Complete all announcement details.")
        return redirect(url_for("notices"))

    con = get_connection()

    con.execute("""
        INSERT INTO notices
        (title, category, description, event_date)
        VALUES (?, ?, ?, ?)
    """, (
        title,
        category,
        description,
        event_date or None
    ))

    con.commit()
    con.close()

    flash("Campus notice published!")

    return redirect(url_for("notices"))


@app.route("/delete-notice/<int:notice_id>", methods=["POST"])
@faculty_required
def delete_notice(notice_id):
    con = get_connection()

    con.execute(
        "DELETE FROM notices WHERE id = ?",
        (notice_id,)
    )

    con.commit()
    con.close()

    flash("Notice deleted.")

    return redirect(url_for("notices"))


# --------------------------------------------------
# STUDENT PROFILE
# --------------------------------------------------

@app.route("/student-profile")
def student_profile():
    con = get_connection()

    student = con.execute("""
        SELECT *
        FROM students
        ORDER BY id
        LIMIT 1
    """).fetchone()

    marks_list = []

    if student:
        marks_list = con.execute("""
            SELECT *
            FROM marks
            WHERE register_number = ?
              AND semester = ?
            ORDER BY subject
        """, (
            student["register_number"],
            student["semester"]
        )).fetchall()

    obtained = sum(
        m["internal_marks"] + m["external_marks"]
        for m in marks_list
    )

    possible = sum(
        m["maximum_marks"]
        for m in marks_list
    )

    percentage = (
        obtained / possible * 100
        if possible else 0
    )

    con.close()

    return render_template(
        "student_profile.html",
        student=student,
        marks=marks_list,
        total_obtained=obtained,
        percentage=percentage
    )


# --------------------------------------------------
# OTHER CAMPUS PAGES
# --------------------------------------------------

@app.route("/assistant")
def assistant():
    return render_template("assistant.html")


@app.route("/attendance")
def attendance():
    return render_template("attendance.html")


@app.route("/study-planner")
def study_planner():
    return render_template("study_planner.html")


@app.route("/career-resources")
def career_resources():
    return render_template("career_resources.html")


# --------------------------------------------------
# FACULTY LOGIN
# --------------------------------------------------

@app.route("/faculty-login", methods=["GET", "POST"])
def faculty_login():

    if "faculty_id" in session:
        return redirect(url_for("faculty"))

    if request.method == "POST":

        faculty_id = request.form.get(
            "faculty_id", ""
        ).strip()

        password = request.form.get("password", "")

        if not faculty_id or not password:
            flash("Enter Faculty ID and password.")
            return render_template("faculty_login.html")

        con = get_connection()

        faculty_record = con.execute("""
            SELECT *
            FROM faculty
            WHERE faculty_id = ?
              AND is_active = 1
        """, (faculty_id,)).fetchone()

        con.close()

        if (
            faculty_record
            and faculty_record["password_hash"]
            and check_password_hash(
                faculty_record["password_hash"],
                password
            )
        ):
            session.clear()

            session["faculty_id"] = faculty_record["faculty_id"]
            session["faculty_name"] = faculty_record["name"]

            flash("Faculty login successful!")

            return redirect(url_for("faculty"))

        flash("Invalid Faculty ID or password.")

    return render_template("faculty_login.html")


# --------------------------------------------------
# FACULTY DASHBOARD
# --------------------------------------------------

@app.route("/faculty")
@faculty_required
def faculty():
    con = get_connection()

    student_count = con.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    marks_count = con.execute(
        "SELECT COUNT(*) FROM marks"
    ).fetchone()[0]

    notice_count = con.execute(
        "SELECT COUNT(*) FROM notices"
    ).fetchone()[0]

    attendance_count = con.execute(
        "SELECT COUNT(*) FROM attendance"
    ).fetchone()[0]

    con.close()

    return render_template(
        "faculty.html",
        student_count=student_count,
        marks_count=marks_count,
        notice_count=notice_count,
        attendance_count=attendance_count
    )


# --------------------------------------------------
# FACULTY ATTENDANCE MANAGEMENT
# --------------------------------------------------

@app.route("/faculty/attendance", methods=["GET", "POST"])
@faculty_required
def faculty_attendance():

    con = get_connection()

    if request.method == "POST":

        reg = request.form.get(
            "register_number", ""
        ).strip()

        subject = request.form.get(
            "subject", ""
        ).strip()

        date = request.form.get(
            "attendance_date", ""
        ).strip()

        status = request.form.get(
            "status", ""
        ).strip()

        if (
            not all([reg, subject, date])
            or status not in ["Present", "Absent"]
        ):
            con.close()
            flash("Please complete all attendance fields.")
            return redirect(url_for("faculty_attendance"))

        student = con.execute("""
            SELECT id
            FROM students
            WHERE register_number = ?
        """, (reg,)).fetchone()

        if not student:
            con.close()
            flash("Student not found.")
            return redirect(url_for("faculty_attendance"))

        try:
            con.execute("""
                INSERT INTO attendance
                (
                    register_number,
                    subject,
                    attendance_date,
                    status
                )
                VALUES (?, ?, ?, ?)

                ON CONFLICT(
                    register_number,
                    subject,
                    attendance_date
                )
                DO UPDATE SET status = excluded.status
            """, (reg, subject, date, status))

            con.commit()
            flash("Attendance saved successfully!")

        except sqlite3.Error:
            con.rollback()
            flash("Could not save attendance.")

        finally:
            con.close()

        return redirect(url_for("faculty_attendance"))

    students_list = con.execute("""
        SELECT register_number, name
        FROM students
        ORDER BY name
    """).fetchall()

    records = con.execute("""
        SELECT a.*, s.name
        FROM attendance a
        LEFT JOIN students s
        ON s.register_number = a.register_number
        ORDER BY a.attendance_date DESC, s.name
        LIMIT 100
    """).fetchall()

    con.close()

    return render_template(
        "faculty_attendance.html",
        students=students_list,
        records=records
    )


# --------------------------------------------------
# FACULTY PERFORMANCE DASHBOARD
# --------------------------------------------------

@app.route("/faculty/performance")
@faculty_required
def faculty_performance():

    con = get_connection()

    students_list = con.execute("""
        SELECT *
        FROM students
        ORDER BY name
    """).fetchall()

    performance = []

    for student in students_list:

        reg = student["register_number"]

        marks = con.execute("""
            SELECT
                SUM(internal_marks + external_marks) AS obtained,
                SUM(maximum_marks) AS maximum
            FROM marks
            WHERE register_number = ?
        """, (reg,)).fetchone()

        attendance_data = con.execute("""
            SELECT
                SUM(
                    CASE
                        WHEN status = 'Present' THEN 1
                        ELSE 0
                    END
                ) AS present,
                COUNT(*) AS total
            FROM attendance
            WHERE register_number = ?
        """, (reg,)).fetchone()

        obtained = marks["obtained"] or 0
        maximum = marks["maximum"] or 0

        marks_percent = (
            obtained / maximum * 100
            if maximum else 0
        )

        present = attendance_data["present"] or 0
        total = attendance_data["total"] or 0

        attendance_percent = (
            present / total * 100
            if total else 0
        )

        performance.append({
            "name": student["name"],
            "register_number": reg,
            "department": student["department"],
            "semester": student["semester"],
            "marks_percentage": round(marks_percent, 1),
            "attendance_percentage": round(attendance_percent, 1),
            "attendance_total": total
        })

    con.close()

    return render_template(
        "faculty_performance.html",
        performance=performance
    )


# --------------------------------------------------
# STUDENT LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("home"))


# --------------------------------------------------
# FACULTY LOGOUT
# --------------------------------------------------

@app.route("/faculty-logout")
@faculty_required
def faculty_logout():

    session.pop("faculty_id", None)
    session.pop("faculty_name", None)

    flash("Faculty logged out successfully.")

    return redirect(url_for("home"))


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
