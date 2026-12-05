from core.db_singleton import DatabaseConnection


class EnrollmentRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_student_timetable(self, student_id):
        cursor = self.db.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT e.enrollment_id, s.section_id, c.course_id, c.course_name, c.credit_hours,
                   s.semester, s.room, s.day_of_week, s.start_time, s.end_time
            FROM enrollment e
            JOIN section s ON e.section_id = s.section_id
            JOIN course c ON s.course_id = c.course_id
            WHERE e.student_id = %s AND e.status = 'Enrolled'
            """,
            (student_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def get_student_transcript(self, student_id):
        cursor = self.db.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.course_id, c.course_name, c.credit_hours, s.semester,
                   e.status, e.grade_mark, e.grade_letter
            FROM enrollment e
            JOIN section s ON e.section_id = s.section_id
            JOIN course c ON s.course_id = c.course_id
            WHERE e.student_id = %s AND e.status = 'Passed'
            """,
            (student_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def get_prerequisites(self, course_id):
        cursor = self.db.cursor(dictionary=True)
        cursor.execute(
            "SELECT prerequisite_course_id FROM prerequisite WHERE course_id = %s",
            (course_id,),
        )
        rows = [r["prerequisite_course_id"] for r in cursor.fetchall()]
        cursor.close()
        return rows

    def enroll(self, student_id, section_id):
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO enrollment (student_id, section_id, status) VALUES (%s, %s, 'Enrolled')",
            (student_id, section_id),
        )
        self.db.commit()
        cursor.close()

    def drop(self, student_id, enrollment_id):
        cursor = self.db.cursor()
        cursor.execute(
            "DELETE FROM enrollment WHERE enrollment_id = %s AND student_id = %s AND status = 'Enrolled'",
            (enrollment_id, student_id),
        )
        self.db.commit()
        cursor.close()

    def has_passed_with_b_or_higher(self, student_id, course_id):
        cursor = self.db.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM enrollment e
            JOIN section s ON e.section_id = s.section_id
            WHERE e.student_id = %s
            AND s.course_id = %s
            AND e.status = 'Passed'
            AND UPPER(e.grade_letter) IN ('A', 'A-', 'B+', 'B')
            LIMIT 1
            """,
            (student_id, course_id),
        )
        result = cursor.fetchone()
        cursor.close()
        return result is not None
    