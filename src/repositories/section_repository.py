from core.db_singleton import DatabaseConnection
from models.entities import Section


class SectionRepository:
    def __init__(self, db_connection=None):
        self.db = db_connection if db_connection is not None else DatabaseConnection().get_connection()

    def _require_db(self):
        if self.db is None:
            self.db = DatabaseConnection().get_connection()
        if self.db is None:
            raise ConnectionError("Cannot connect to MySQL database. Make sure XAMPP/MySQL Server is running.")
        return self.db

    def get_all(self, search="", semester=""):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        query = """
            SELECT s.*, c.course_name, c.credit_hours,
                   CONCAT(COALESCE(i.first_name, 'TBA'), ' ', COALESCE(i.last_name, '')) AS instructor_name,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = s.section_id AND e.status = 'Enrolled') AS enrolled_count
            FROM sections s
            JOIN courses c ON s.course_id = c.course_id
            LEFT JOIN instructors i ON s.instructor_id = i.instructor_id
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND (c.course_name LIKE %s OR s.room LIKE %s OR s.semester LIKE %s)"
            like = f"%{search}%"
            params.extend([like, like, like])
        if semester:
            query += " AND s.semester = %s"
            params.append(semester)
        query += " ORDER BY s.semester DESC, s.section_id ASC"

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        cursor.close()
        return [Section(**row) for row in rows]

    def get_by_id(self, section_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.*, c.course_name, c.credit_hours,
                   CONCAT(COALESCE(i.first_name, 'TBA'), ' ', COALESCE(i.last_name, '')) AS instructor_name,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = s.section_id AND e.status = 'Enrolled') AS enrolled_count
            FROM sections s
            JOIN courses c ON s.course_id = c.course_id
            LEFT JOIN instructors i ON s.instructor_id = i.instructor_id
            WHERE s.section_id=%s
        """, (section_id,))
        row = cursor.fetchone()
        cursor.close()
        return Section(**row) if row else None

    def get_by_instructor(self, instructor_id):
        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.*, c.course_name, c.credit_hours,
                   (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = s.section_id) AS enrolled_count
            FROM sections s
            JOIN courses c ON s.course_id = c.course_id
            WHERE s.instructor_id=%s
            ORDER BY s.semester DESC, s.section_id ASC
        """, (instructor_id,))
        rows = cursor.fetchall()
        cursor.close()
        return [Section(**row) for row in rows]

   
    def create(self, course_id, instructor_id, registrar_id, semester,
            capacity, room, days, start_time, end_time):

        db = self._require_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT room, instructor_id, days, start_time, end_time
            FROM sections
            WHERE semester = %s
        """, (semester,))

        for old_room, old_instructor, old_days, old_start, old_end in cursor.fetchall():

            if days.strip().lower() != str(old_days).strip().lower():
                continue

            overlap = start_time < old_end and end_time > old_start

            if overlap:
                if room.strip().lower() == str(old_room).strip().lower():
                    cursor.close()
                    raise ValueError("Room is already booked at this time!")

                if instructor_id and old_instructor == int(instructor_id):
                    cursor.close()
                    raise ValueError("Instructor already has a section at this time!")

        cursor.execute("""
            INSERT INTO sections
            (course_id, instructor_id, registrar_id, semester, capacity,
            room, days, start_time, end_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (int(course_id), int(instructor_id) if instructor_id else None,
            registrar_id, semester, int(capacity), room, days, start_time, end_time))

        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return new_id


    def delete(self, section_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM sections WHERE section_id=%s", (section_id,))
        db.commit()
        cursor.close()
        