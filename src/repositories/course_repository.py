from core.db_singleton import DatabaseConnection
from models.entities import Course


class CourseRepository:
    def __init__(self, db_connection=None):
        self.db = db_connection if db_connection is not None else DatabaseConnection().get_connection()

    def _require_db(self):
        if self.db is None:
            self.db = DatabaseConnection().get_connection()
        if self.db is None:
            raise ConnectionError("Cannot connect to MySQL database. Make sure XAMPP/MySQL Server is running.")
        return self.db

    def get_all(self, search=""):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        if search:
            cursor.execute(
                "SELECT * FROM courses WHERE course_name LIKE %s ORDER BY course_id",
                (f"%{search}%",)
            )
        else:
            cursor.execute("SELECT * FROM courses ORDER BY course_id")
        rows = cursor.fetchall()

        cursor.execute("""
            SELECT p.course_id, c.course_id AS prereq_id, c.course_name
            FROM prerequisites p
            JOIN courses c ON p.prerequisite_course_id = c.course_id
        """)
        prereq_rows = cursor.fetchall()
        cursor.close()

        prereq_map = {}
        for pr in prereq_rows:
            prereq_map.setdefault(pr["course_id"], []).append(pr["course_name"])

        courses = []
        for row in rows:
            courses.append(Course(
                course_id=row["course_id"],
                course_name=row["course_name"],
                credit_hours=row["credit_hours"],
                admin_id=row["admin_id"],
                prerequisites=prereq_map.get(row["course_id"], [])
            ))
        return courses

    def get_by_id(self, course_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM courses WHERE course_id=%s", (course_id,))
        row = cursor.fetchone()
        cursor.close()
        return Course(**row) if row else None

    def create(self, course_name, credit_hours, admin_id, prerequisite_ids=None):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO courses (admin_id, course_name, credit_hours) VALUES (%s, %s, %s)",
            (admin_id, course_name, int(credit_hours))
        )
        new_course_id = cursor.lastrowid
        if prerequisite_ids:
            for pid in prerequisite_ids:
                if pid and int(pid) != new_course_id:
                    cursor.execute(
                        "INSERT IGNORE INTO prerequisites (course_id, prerequisite_course_id) VALUES (%s, %s)",
                        (new_course_id, int(pid))
                    )
        db.commit()
        cursor.close()
        return new_course_id

    def delete(self, course_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM courses WHERE course_id=%s", (course_id,))
        db.commit()
        cursor.close()
