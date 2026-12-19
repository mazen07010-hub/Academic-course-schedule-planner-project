from core.db_singleton import DatabaseConnection
from models.entities import Section, AcademicRules


class SectionRepository:
    def __init__(self, db_connection=None):
        self.db = db_connection if db_connection is not None else DatabaseConnection().get_connection()

    def _require_db(self):
        if self.db is None:
            self.db = DatabaseConnection().get_connection()
        if self.db is None:
            raise ConnectionError("Cannot connect to MySQL database. Make sure XAMPP/MySQL Server is running.")
        return self.db

    def _check_schedule_conflicts(self, cursor, semester, room, instructor_id,
                                  days, start_time, end_time, exclude_section_id=None):
        query = """
            SELECT section_id, room, instructor_id, days, start_time, end_time
            FROM sections
            WHERE LOWER(TRIM(semester)) = LOWER(TRIM(%s))
        """
        params = [semester]
        if exclude_section_id is not None:
            query += " AND section_id != %s"
            params.append(int(exclude_section_id))

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        target_room = " ".join(str(room).strip().lower().split())
        inst_id = int(instructor_id) if instructor_id is not None and str(instructor_id).strip() != "" else None

        for row in rows:
            if AcademicRules.sections_conflict(
                days, start_time, end_time,
                row["days"], row["start_time"], row["end_time"]
            ):
                existing_room = " ".join(str(row["room"]).strip().lower().split())
                if target_room == existing_room:
                    raise ValueError(
                        f"Hall '{room}' is already booked by Section #{row['section_id']} "
                        f"({row['days']} {row['start_time']}-{row['end_time']}) in {semester}."
                    )
                if inst_id is not None and row["instructor_id"] == inst_id:
                    raise ValueError(
                        f"Instructor already has Section #{row['section_id']} "
                        f"({row['days']} {row['start_time']}-{row['end_time']}) in {semester}."
                    )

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
        semester = (semester or "").strip()
        room = (room or "").strip()
        days = (days or "").strip()
        start_time = (start_time or "").strip()
        end_time = (end_time or "").strip()
        inst_id = int(instructor_id) if instructor_id is not None and str(instructor_id).strip() != "" else None

        if not semester:
            raise ValueError("Semester is required.")
        if not room:
            raise ValueError("Room / lecture hall is required.")
        if not days:
            raise ValueError("Days are required.")
        if not AcademicRules.is_valid_time_range(start_time, end_time):
            raise ValueError("End time must be after start time.")
        if int(capacity) < 1:
            raise ValueError("Capacity must be at least 1.")

        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        try:
            self._check_schedule_conflicts(
                cursor,
                semester=semester,
                room=room,
                instructor_id=inst_id,
                days=days,
                start_time=start_time,
                end_time=end_time,
            )

            cursor.execute("""
                INSERT INTO sections
                (course_id, instructor_id, registrar_id, semester, capacity,
                room, days, start_time, end_time)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                int(course_id),
                inst_id,
                registrar_id,
                semester,
                int(capacity),
                room,
                days,
                start_time,
                end_time,
            ))

            db.commit()
            return cursor.lastrowid
        finally:
            cursor.close()

    def update_time(self, section_id, days, start_time, end_time):
        days = (days or "").strip()
        start_time = (start_time or "").strip()
        end_time = (end_time or "").strip()

        if not days:
            raise ValueError("Days are required.")
        if not start_time or not end_time:
            raise ValueError("Start time and end time are required.")
        if not AcademicRules.is_valid_time_range(start_time, end_time):
            raise ValueError("End time must be after start time.")

        db = self._require_db()
        cursor = db.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM sections WHERE section_id = %s", (int(section_id),))
            existing = cursor.fetchone()
            if not existing:
                raise ValueError(f"Section #{section_id} not found.")

            self._check_schedule_conflicts(
                cursor,
                semester=existing["semester"],
                room=existing["room"],
                instructor_id=existing["instructor_id"],
                days=days,
                start_time=start_time,
                end_time=end_time,
                exclude_section_id=section_id,
            )

            cursor.execute("""
                UPDATE sections
                SET days = %s, start_time = %s, end_time = %s
                WHERE section_id = %s
            """, (days, start_time, end_time, int(section_id)))
            db.commit()
        finally:
            cursor.close()

    def delete(self, section_id):
        db = self._require_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM sections WHERE section_id=%s", (section_id,))
        db.commit()
        cursor.close()
