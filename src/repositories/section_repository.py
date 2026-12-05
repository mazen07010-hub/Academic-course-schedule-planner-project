from core.db_singleton import DatabaseConnection
from models.entities import Section


class SectionRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_all(self, search=None):
        cursor = self.db.cursor(dictionary=True)
        base_sql = """
            SELECT s.*, c.course_name, c.credit_hours,
                   (SELECT COUNT(*) FROM enrollment e
                    WHERE e.section_id = s.section_id AND e.status = 'Enrolled') AS enrolled_count
            FROM section s
            JOIN course c ON s.course_id = c.course_id
        """
        if search:
            cursor.execute(base_sql + " WHERE c.course_name LIKE %s", (f"%{search}%",))
        else:
            cursor.execute(base_sql)
        rows = cursor.fetchall()
        cursor.close()
        return [Section(**row) for row in rows]

    def get_by_id(self, section_id):
        cursor = self.db.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT s.*, c.course_name, c.credit_hours,
                   (SELECT COUNT(*) FROM enrollment e
                    WHERE e.section_id = s.section_id AND e.status = 'Enrolled') AS enrolled_count
            FROM section s
            JOIN course c ON s.course_id = c.course_id
            WHERE s.section_id = %s
            """,
            (section_id,),
        )
        row = cursor.fetchone()
        cursor.close()
        return Section(**row) if row else None

    def create(self, course_id, registrar_id, semester, capacity, room, day_of_week, start_time, end_time):
        cursor = self.db.cursor()
        cursor.execute(
            """
            INSERT INTO section (course_id, instructor_id, registrar_id, semester, capacity, room, day_of_week, start_time, end_time)
            VALUES (%s, 1, %s, %s, %s, %s, %s, %s, %s)
            """,
            (course_id, registrar_id, semester, capacity, room, day_of_week, start_time, end_time),
        )
        self.db.commit()
        cursor.close()

    def delete(self, section_id):
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM section WHERE section_id = %s", (section_id,))
        self.db.commit()
        cursor.close()
