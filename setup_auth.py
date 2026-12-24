
from werkzeug.security import generate_password_hash
from database.db import initialize_database, get_connection


def create_faculty():
    initialize_database()

    print("\n===== GMU FACULTY ACCOUNT CREATION =====\n")

    faculty_id = input("Enter Faculty ID: ").strip()
    name = input("Enter Faculty Name: ").strip()

    # Visible password input
    password = input("Enter Password: ")
    confirm = input("Confirm Password: ")

    if not faculty_id or not name or not password:
        print("\nAll fields are required.")
        return

    if len(password) < 8:
        print("\nPassword must contain at least 8 characters.")
        return

    if password != confirm:
        print("\nPasswords do not match.")
        return

    con = get_connection()

    try:
        con.execute(
            """
            INSERT INTO faculty
            (faculty_id, name, password_hash, is_active)
            VALUES (?, ?, ?, 1)
            """,
            (
                faculty_id,
                name,
                generate_password_hash(password)
            )
        )

        con.commit()
        print("\nFaculty account created successfully!")

    except Exception as error:
        print("\nAccount creation failed:", error)

    finally:
        con.close()


if __name__ == "__main__":
    create_faculty()
