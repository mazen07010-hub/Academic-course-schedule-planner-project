from core.db_singleton import DatabaseConnection
from models.entities import Course


class CourseRepository:
    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def get_all(self, search=None):
        cursor = self.db.cursor(dictionary=True)
        base_sql = """
            SELECT c.course_id, c.admin_id, c.course_name, c.credit_hours,
                   GROUP_CONCAT(p_course.course_name SEPARATOR ', ') AS prerequisites
            FROM course c
            LEFT JOIN prerequisite p ON c.course_id = p.course_id
            LEFT JOIN course p_course ON p.prerequisite_course_id = p_course.course_id
        """
        if search:
            cursor.execute(
                base_sql + " WHERE c.course_name LIKE %s GROUP BY c.course_id",
                (f"%{search}%",),
            )
        else:
            cursor.execute(base_sql + " GROUP BY c.course_id")
        rows = cursor.fetchall()
        cursor.close()
        return [Course(**row) for row in rows]

    def create(self, admin_id, course_name, credit_hours, prerequisite_ids=None):
        cursor = self.db.cursor()
        try:
            cursor.execute(
                "INSERT INTO course (admin_id, course_name, credit_hours) VALUES (%s, %s, %s)",
                (admin_id, course_name, credit_hours),
            )
            new_course_id = cursor.lastrowid

            if prerequisite_ids:
                for prereq_id in prerequisite_ids:
                    if prereq_id:
                        cursor.execute(
                            "INSERT INTO prerequisite (course_id, prerequisite_course_id) VALUES (%s, %s)",
                            (new_course_id, int(prereq_id)),
                        )

            self.db.commit()
            return new_course_id
        except Exception as e:
            self.db.rollback()
            raise e
        finally:
            cursor.close()

    def delete(self, course_id):
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM course WHERE course_id = %s", (course_id,))
        self.db.commit()
        cursor.close()