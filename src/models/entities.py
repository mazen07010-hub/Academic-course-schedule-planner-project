class Section:
    def __init__(
        self, section_id, course_id, instructor_id, registrar_id,
        semester, capacity, room, day_of_week, start_time, end_time,
        course_name=None, credit_hours=None, enrolled_count=0
    ):
        self.section_id = section_id
        self.course_id = course_id
        self.instructor_id = instructor_id
        self.registrar_id = registrar_id
        self.semester = semester
        self.capacity = capacity
        self.room = room
        self.day_of_week = day_of_week
        self.start_time = start_time
        self.end_time = end_time
        self.course_name = course_name
        self.credit_hours = credit_hours
        self.enrolled_count = enrolled_count
class Course:
    def __init__(self, course_id, admin_id, course_name, credit_hours, prerequisites=None):
        self.course_id = course_id
        self.admin_id = admin_id
        self.course_name = course_name
        self.credit_hours = credit_hours
        self.prerequisites = prerequisites or "None"
