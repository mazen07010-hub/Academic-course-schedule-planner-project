from core.db_singleton import DatabaseConnection
from models.entities import Enrollment, AcademicRules


class EnrollmentRepository:
    def __init__(self, db_connection=None):
        self.db = db_connection if db_connection is not None else DatabaseConnection().get_connection()

    def _require_db(self):
        if self.db is None:
            self.db = DatabaseConnection().get_connection()
        if self.db is None:
            raise ConnectionError("Cannot connect to MySQL database. Make sure XAMPP/MySQL Server is running.")
        return self.db

    def get_student_timetable(self, student_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT e.*, s.course_id, c.course_name, c.credit_hours,
                   s.room, s.days, s.start_time, s.end_time, s.semester
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            JOIN courses c ON s.course_id = c.course_id
            WHERE e.student_id=%s AND e.status='Enrolled'
            ORDER BY s.days, s.start_time
        """, (student_id,))
        rows = cursor.fetchall()
        cursor.close()
        return [Enrollment(**row) for row in rows]

    def get_student_transcript(self, student_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT e.*, s.course_id, c.course_name, c.credit_hours,
                   s.room, s.days, s.start_time, s.end_time, s.semester
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            JOIN courses c ON s.course_id = c.course_id
            WHERE e.student_id=%s AND e.grade_letter IS NOT NULL
            ORDER BY s.semester ASC, c.course_name ASC
        """, (student_id,))
        rows = cursor.fetchall()
        cursor.close()
        return [Enrollment(**row) for row in rows]

    def get_section_enrollments(self, section_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT e.*, s.course_id, c.course_name, c.credit_hours, s.semester,
                   CONCAT(st.first_name, ' ', st.last_name) AS student_name,
                   st.email AS student_email
            FROM enrollments e
            JOIN students st ON e.student_id = st.student_id
            JOIN sections s ON e.section_id = s.section_id
            JOIN courses c ON s.course_id = c.course_id
            WHERE e.section_id=%s
            ORDER BY st.first_name, st.last_name
        """, (section_id,))
        rows = cursor.fetchall()
        cursor.close()
        return [Enrollment(**row) for row in rows]

    def is_already_enrolled_or_passed(self, student_id, course_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT e.status FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE e.student_id=%s AND s.course_id=%s AND e.status IN ('Enrolled', 'Passed')
        """, (student_id, course_id))
        row = cursor.fetchone()
        cursor.close()
        return row[0] if row else None

    def get_enrolled_section_for_course(self, student_id, course_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT e.section_id
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE e.student_id=%s AND s.course_id=%s AND e.status='Enrolled'
            LIMIT 1
        """, (student_id, course_id))
        rows = cursor.fetchall()
        cursor.close()
        return rows[0][0] if rows else None

    def get_enrolled_course_ids(self, student_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT DISTINCT s.course_id
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE e.student_id=%s AND e.status='Enrolled'
        """, (student_id,))
        course_ids = {row[0] for row in cursor.fetchall()}
        cursor.close()
        return course_ids

    def get_best_grades_map(self, student_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT s.course_id, e.grade_letter
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE e.student_id=%s AND e.grade_letter IS NOT NULL
        """, (student_id,))
        rows = cursor.fetchall()
        cursor.close()
        best = {}
        for course_id, letter in rows:
            if letter in AcademicRules.GRADE_POINTS:
                prev = best.get(course_id)
                if prev is None or AcademicRules.GRADE_POINTS[letter] > AcademicRules.GRADE_POINTS[prev]:
                    best[course_id] = letter
        return best

    def get_best_grade_for_course(self, student_id, course_id):
        return self.get_best_grades_map(student_id).get(course_id)

    def has_seat_available(self, section_id, capacity):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM enrollments WHERE section_id=%s AND status='Enrolled'",
            (section_id,)
        )
        enrolled_count = cursor.fetchone()[0]
        cursor.close()
        return enrolled_count < capacity

    def find_time_conflict(self, student_id, new_section):
        current = self.get_student_timetable(student_id)
        for item in current:
            if item.semester == new_section.semester:
                if AcademicRules.sections_conflict(
                    new_section.days, new_section.start_time, new_section.end_time,
                    item.days, item.start_time, item.end_time
                ):
                    return item
        return None

    def get_missing_prerequisites(self, student_id, course_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT p.prerequisite_course_id, c.course_name
            FROM prerequisites p
            JOIN courses c ON p.prerequisite_course_id = c.course_id
            WHERE p.course_id=%s
        """, (course_id,))
        prereqs = cursor.fetchall()
        if not prereqs:
            cursor.close()
            return []

        cursor.execute("""
            SELECT DISTINCT s.course_id
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE e.student_id=%s AND e.status='Passed'
        """, (student_id,))
        passed_ids = {row["course_id"] for row in cursor.fetchall()}
        cursor.close()
        return [p["course_name"] for p in prereqs if p["prerequisite_course_id"] not in passed_ids]

    def get_registered_credit_hours(self, student_id, semester=None):
        current = self.get_student_timetable(student_id)
        if semester:
            return sum(e.credit_hours for e in current if e.semester == semester)
        return sum(e.credit_hours for e in current)

    def enroll(self, student_id, section_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("SELECT course_id FROM sections WHERE section_id=%s", (section_id,))
        sec_rows = cursor.fetchall()
        if sec_rows:
            course_id = sec_rows[0][0]
            cursor.execute("""
                SELECT e.section_id FROM enrollments e
                JOIN sections s ON e.section_id = s.section_id
                WHERE e.student_id=%s AND s.course_id=%s AND e.status='Enrolled'
                LIMIT 1
            """, (student_id, course_id))
            existing_rows = cursor.fetchall()
            if existing_rows:
                cursor.close()
                raise ValueError(
                    f"Cannot register: you are already enrolled in Section #{existing_rows[0][0]} of this course."
                )
        cursor.execute(
            "INSERT INTO enrollments (student_id, section_id, status) VALUES (%s, %s, 'Enrolled')",
            (student_id, section_id)
        )
        db.commit()
        cursor.close()

    def drop(self, enrollment_id, student_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute(
            "DELETE FROM enrollments WHERE enrollment_id=%s AND student_id=%s AND status='Enrolled'",
            (enrollment_id, student_id)
        )
        db.commit()
        cursor.close()

    def assign_or_update_grade(self, enrollment_id, grade_mark):
        mark = float(grade_mark)
        if mark < 0 or mark > 100:
            raise ValueError("Grade mark must be between 0 and 100.")
        letter = AcademicRules.mark_to_letter(mark)
        status = "Passed" if letter != "F" else "Failed"

        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT student_id FROM enrollments WHERE enrollment_id=%s", (enrollment_id,))
        row = cursor.fetchone()
        if not row:
            cursor.close()
            raise ValueError("Enrollment record not found.")
        student_id = row["student_id"]

        cursor.execute(
            "UPDATE enrollments SET grade_mark=%s, grade_letter=%s, status=%s WHERE enrollment_id=%s",
            (mark, letter, status, enrollment_id)
        )

        cursor.execute("""
            SELECT COALESCE(SUM(credit_hours), 0) AS total_earned
            FROM (
                SELECT DISTINCT s.course_id, c.credit_hours
                FROM enrollments e
                JOIN sections s ON e.section_id = s.section_id
                JOIN courses c ON s.course_id = c.course_id
                WHERE e.student_id=%s AND e.status='Passed'
            ) AS passed_courses
        """, (student_id,))
        earned = cursor.fetchone()["total_earned"]
        cursor.execute(
            "UPDATE students SET earned_credit_hours=%s WHERE student_id=%s",
            (earned, student_id)
        )
        db.commit()
        cursor.close()
        return letter, status