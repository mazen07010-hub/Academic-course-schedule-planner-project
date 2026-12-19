import random
import re
from core.db_singleton import DatabaseConnection
from werkzeug.security import generate_password_hash, check_password_hash
from models.entities import Student, Instructor


def validate_password_strength(password):
    if not password or not isinstance(password, str) or len(password) < 4:
        return False, "Password must be at least 4 characters long."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number."
    if not re.search(r"[^A-Za-z0-9\s]", password):
        return False, "Password must contain at least one special character (e.g. !@#$%^&*)."
    return True, None


def hash_password(plain_password):
    return generate_password_hash(plain_password, method="pbkdf2:sha256")


def verify_password(stored_password, provided_password):
    if not stored_password:
        return False
    if stored_password.startswith("pbkdf2:") or stored_password.startswith("scrypt:"):
        return check_password_hash(stored_password, provided_password)
    return stored_password == provided_password


class UserRepository:
    TABLE_MAP = {
        "student": ("students", "student_id"),
        "admin": ("administrators", "admin_id"),
        "registrar": ("registrars", "registrar_id"),
        "instructor": ("instructors", "instructor_id"),
    }

    ROLE_LABELS = {
        "student": "Student",
        "instructor": "Instructor",
        "registrar": "Registrar",
        "admin": "Administrator",
    }

    def __init__(self, db_connection=None):
        self.db = db_connection if db_connection is not None else DatabaseConnection().get_connection()

    def _require_db(self):
        if self.db is None:
            self.db = DatabaseConnection().get_connection()
        if self.db is None:
            raise ConnectionError("Cannot connect to MySQL database. Make sure XAMPP/MySQL Server is running.")
        return self.db

    def authenticate(self, email, password, role):
        if role not in self.TABLE_MAP:
            return None, "Invalid role selected."
        db = self._require_db()
        table, id_col = self.TABLE_MAP[role]
        cursor = db.cursor(dictionary=True)
        cursor.execute(f"SELECT * FROM {table} WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if not user or not verify_password(user["password"], password):
            return None, "Invalid email or password."
        if not user.get("is_verified", 1):
            return None, "Your account is not verified yet. Please verify your email first."

        user["id"] = user[id_col]
        user["role"] = role
        return user, None

    def register_student(self, first_name, middle_name, last_name, email, password):
        is_strong, pw_err = validate_password_strength(password)
        if not is_strong:
            return None, pw_err

        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT student_id FROM students WHERE email=%s", (email,))
        if cursor.fetchone():
            cursor.close()
            return None, "An account with this email already exists."

        code = str(random.randint(100000, 999999))
        pw_hash = hash_password(password)
        cursor.execute(
            """
            INSERT INTO students (first_name, middle_name, last_name, email, password, earned_credit_hours, is_verified, verification_code)
            VALUES (%s, %s, %s, %s, %s, 0, 0, %s)
            """,
            (first_name, middle_name, last_name, email, pw_hash, code)
        )
        db.commit()
        cursor.close()
        return code, None

    def email_exists_in_role(self, email, role):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        for r, (table, id_col) in self.TABLE_MAP.items():
            cursor.execute(f"SELECT {id_col} FROM {table} WHERE email=%s", (email,))
            if cursor.fetchone():
                cursor.close()
                return r
        cursor.close()
        return None

    def create_user_account(self, role, first_name, middle_name, last_name, email, password, department="CSAI"):
        if role not in self.TABLE_MAP:
            return None, "Invalid account role selected."

        is_strong, pw_err = validate_password_strength(password)
        if not is_strong:
            return None, pw_err

        email = email.strip().lower()
        existing_role = self.email_exists_in_role(email, role)
        if existing_role:
            return None, f"An account with this email already exists ({self.ROLE_LABELS[existing_role]})."

        db = self._require_db()
        cursor = db.cursor()
        pw_hash = hash_password(password)

        if role == "student":
            cursor.execute(
                """
                INSERT INTO students (first_name, middle_name, last_name, email, password, earned_credit_hours, is_verified, verification_code)
                VALUES (%s, %s, %s, %s, %s, 0, 1, NULL)
                """,
                (first_name, middle_name, last_name, email, pw_hash)
            )
        elif role == "instructor":
            dept = (department or "CSAI").strip() or "CSAI"
            cursor.execute(
                """
                INSERT INTO instructors (first_name, middle_name, last_name, email, password, department, is_verified, verification_code)
                VALUES (%s, %s, %s, %s, %s, %s, 1, NULL)
                """,
                (first_name, middle_name, last_name, email, pw_hash, dept)
            )
        elif role == "registrar":
            cursor.execute(
                """
                INSERT INTO registrars (first_name, middle_name, last_name, email, password, is_verified, verification_code)
                VALUES (%s, %s, %s, %s, %s, 1, NULL)
                """,
                (first_name, middle_name, last_name, email, pw_hash)
            )
        else:
            cursor.execute(
                """
                INSERT INTO administrators (first_name, middle_name, last_name, email, password, is_verified, verification_code)
                VALUES (%s, %s, %s, %s, %s, 1, NULL)
                """,
                (first_name, middle_name, last_name, email, pw_hash)
            )

        new_id = cursor.lastrowid
        db.commit()
        cursor.close()
        return new_id, None

    def get_all_users(self, role_filter=None):
        roles = [role_filter] if role_filter in self.TABLE_MAP else ["admin", "registrar", "instructor", "student"]
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        users = []
        for role in roles:
            table, id_col = self.TABLE_MAP[role]
            extra_col = "department" if role == "instructor" else ("earned_credit_hours" if role == "student" else None)
            select_cols = f"{id_col} AS id, first_name, middle_name, last_name, email, is_verified"
            if extra_col:
                select_cols += f", {extra_col}"
            cursor.execute(f"SELECT {select_cols} FROM {table} ORDER BY {id_col} ASC")
            for row in cursor.fetchall():
                parts = [row.get("first_name", ""), row.get("middle_name", ""), row.get("last_name", "")]
                row["full_name"] = " ".join(p for p in parts if p)
                row["role"] = role
                row["role_label"] = self.ROLE_LABELS[role]
                users.append(row)
        cursor.close()
        return users

    def verify_student_email(self, email, code):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT student_id, verification_code FROM students WHERE email=%s",
            (email,)
        )
        row = cursor.fetchone()
        if not row:
            cursor.close()
            return False, "No student account found for that email."
        if row["verification_code"] != code.strip():
            cursor.close()
            return False, "Incorrect verification code."

        cursor.execute(
            "UPDATE students SET is_verified=1, verification_code=NULL WHERE student_id=%s",
            (row["student_id"],)
        )
        db.commit()
        cursor.close()
        return True, "Email verified successfully! You can now log in."

    def get_user_profile(self, user_id, role):
        if role not in self.TABLE_MAP:
            return None
        db = self._require_db()
        table, id_col = self.TABLE_MAP[role]
        cursor = db.cursor(dictionary=True)
        cursor.execute(f"SELECT * FROM {table} WHERE {id_col}=%s", (user_id,))
        row = cursor.fetchone()
        cursor.close()
        if row:
            row["id"] = row[id_col]
            row["role"] = role
        return row

    def change_password(self, user_id, role, current_password, new_password):
        user = self.get_user_profile(user_id, role)
        if not user or not verify_password(user["password"], current_password):
            return False, "Current password is incorrect."
        is_strong, pw_err = validate_password_strength(new_password)
        if not is_strong:
            return False, pw_err
        db = self._require_db()
        table, id_col = self.TABLE_MAP[role]
        cursor = db.cursor()
        cursor.execute(
            f"UPDATE {table} SET password=%s WHERE {id_col}=%s",
            (hash_password(new_password), user_id)
        )
        db.commit()
        cursor.close()
        return True, "Password updated successfully."

    def get_student_by_id(self, student_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE student_id=%s", (student_id,))
        row = cursor.fetchone()
        cursor.close()
        return Student(**row) if row else None

    def get_all_instructors(self):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM instructors ORDER BY first_name")
        rows = cursor.fetchall()
        cursor.close()
        return [Instructor(**row) for row in rows]
