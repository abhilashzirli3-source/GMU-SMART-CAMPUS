from werkzeug.security import generate_password_hash
from database.db import get_connection

faculty_id = input("Enter Faculty ID: ").strip()
name = input("Enter Faculty Name: ").strip()
password = input("Create Password: ").strip()

if not faculty_id or not name or not password:
    print("All fields are required.")
else:
    con = get_connection()
    try:
        con.execute("""
            INSERT INTO faculty (faculty_id, name, password_hash)
            VALUES (?, ?, ?)
        """, (
            faculty_id,
            name,
            generate_password_hash(password)
        ))
        con.commit()
        print("Faculty account created successfully!")
    except Exception as e:
        print("Error:", e)
    finally:
        con.close()