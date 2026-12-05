class Course:
    def __init__(self, course_id, admin_id, course_name, credit_hours, prerequisites=None):
        self.course_id = course_id
        self.admin_id = admin_id
        self.course_name = course_name
        self.credit_hours = credit_hours
        self.prerequisites = prerequisites or "None"