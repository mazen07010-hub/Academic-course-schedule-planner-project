class Student:
    def __init__(self, student_id, first_name, last_name, email,
                 earned_credit_hours=0, password=None, middle_name="",
                 is_verified=1, verification_code=None):
        self.student_id = student_id
        self.first_name = first_name
        self.middle_name = middle_name or ""
        self.last_name = last_name
        self.email = email
        self.password = password
        self.earned_credit_hours = earned_credit_hours or 0
        self.is_verified = is_verified
        self.verification_code = verification_code

    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)


class Instructor:
    def __init__(self, instructor_id, first_name, last_name, email,
                 department="CSAI", password=None, middle_name="",
                 is_verified=1, verification_code=None):
        self.instructor_id = instructor_id
        self.first_name = first_name
        self.middle_name = middle_name or ""
        self.last_name = last_name
        self.email = email
        self.department = department
        self.password = password
        self.is_verified = is_verified
        self.verification_code = verification_code

    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)


class Registrar:
    def __init__(self, registrar_id, first_name, last_name, email,
                 password=None, middle_name="", is_verified=1, verification_code=None):
        self.registrar_id = registrar_id
        self.first_name = first_name
        self.middle_name = middle_name or ""
        self.last_name = last_name
        self.email = email
        self.password = password
        self.is_verified = is_verified
        self.verification_code = verification_code


class Administrator:
    def __init__(self, admin_id, first_name, last_name, email,
                 password=None, middle_name="", is_verified=1, verification_code=None):
        self.admin_id = admin_id
        self.first_name = first_name
        self.middle_name = middle_name or ""
        self.last_name = last_name
        self.email = email
        self.password = password
        self.is_verified = is_verified
        self.verification_code = verification_code


class Course:
    def __init__(self, course_id, course_name, credit_hours, admin_id=None, prerequisites=None):
        self.course_id = course_id
        self.course_name = course_name
        self.credit_hours = int(credit_hours)
        self.admin_id = admin_id
        self.prerequisites = prerequisites or []


class Section:
    def __init__(self, section_id, course_id, semester, capacity, room,
                 start_time, end_time, days="Sun/Tue", instructor_id=None,
                 registrar_id=None, course_name=None, credit_hours=None,
                 instructor_name=None, enrolled_count=0):
        self.section_id = section_id
        self.course_id = course_id
        self.instructor_id = instructor_id
        self.registrar_id = registrar_id
        self.semester = semester
        self.capacity = int(capacity)
        self.room = room
        self.days = days or "Sun/Tue"
        self.start_time = start_time
        self.end_time = end_time
        self.course_name = course_name
        self.credit_hours = credit_hours
        self.instructor_name = instructor_name or "TBA"
        self.enrolled_count = int(enrolled_count or 0)

    @property
    def seats_remaining(self):
        return max(0, self.capacity - self.enrolled_count)


class Enrollment:
    def __init__(self, enrollment_id, student_id, section_id, status="Enrolled",
                 grade_mark=None, grade_letter=None, course_id=None, course_name=None,
                 credit_hours=None, room=None, days=None, start_time=None,
                 end_time=None, semester=None, student_name=None, student_email=None):
        self.enrollment_id = enrollment_id
        self.student_id = student_id
        self.section_id = section_id
        self.status = status
        self.grade_mark = grade_mark
        self.grade_letter = grade_letter
        self.course_id = course_id
        self.course_name = course_name
        self.credit_hours = int(credit_hours) if credit_hours is not None else 0
        self.room = room
        self.days = days or "Sun/Tue"
        self.start_time = start_time
        self.end_time = end_time
        self.semester = semester
        self.student_name = student_name
        self.student_email = student_email


class AcademicRules:
    GRADE_POINTS = {
        "A": 4.0,
        "A-": 3.7,
        "B+": 3.3,
        "B": 3.0,
        "B-": 2.7,
        "C+": 2.3,
        "C": 2.0,
        "C-": 1.7,
        "D+": 1.3,
        "D": 1.0,
        "F": 0.0,
    }

    @staticmethod
    def mark_to_letter(mark):
        m = float(mark)
        if m >= 90:
            return "A"
        elif m >= 85:
            return "A-"
        elif m >= 82:
            return "B+"
        elif m >= 78:
            return "B"
        elif m >= 74:
            return "B-"
        elif m >= 70:
            return "C+"
        elif m >= 66:
            return "C"
        elif m >= 62:
            return "C-"
        elif m >= 58:
            return "D+"
        elif m >= 50:
            return "D"
        return "F"

    @classmethod
    def can_retake_for_enhancement(cls, grade_letter):
        """FR21: Return True if grade is B (3.0) or lower."""
        if not grade_letter:
            return False
        points = cls.GRADE_POINTS.get(grade_letter.strip().upper())
        return points is not None and points <= cls.GRADE_POINTS["B"]

    @classmethod
    def calculate_gpa(cls, enrollments):
        best_by_course = {}
        no_course = []
        for e in enrollments:
            if e.grade_letter in cls.GRADE_POINTS and e.credit_hours:
                if e.course_id is not None:
                    prev = best_by_course.get(e.course_id)
                    if prev is None or cls.GRADE_POINTS[e.grade_letter] > cls.GRADE_POINTS[prev.grade_letter]:
                        best_by_course[e.course_id] = e
                else:
                    no_course.append(e)

        counted = list(best_by_course.values()) + no_course
        total_points = sum(cls.GRADE_POINTS[e.grade_letter] * e.credit_hours for e in counted)
        total_credits = sum(e.credit_hours for e in counted)
        if total_credits == 0:
            return None
        return round(total_points / total_credits, 2)

    @staticmethod
    def credit_hour_limit(cgpa):
        if cgpa is None:
            return 18
        if cgpa >= 3.0:
            return 21
        elif cgpa >= 2.0:
            return 18
        else:
            return 12

    @staticmethod
    def _time_to_minutes(t_str):
        parts = str(t_str).strip().split(":")
        if len(parts) < 2:
            raise ValueError("Invalid time format.")
        hours = int(parts[0])
        minutes = int(parts[1])
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            raise ValueError("Time out of range.")
        return hours * 60 + minutes

    @classmethod
    def is_valid_time_range(cls, start_time, end_time):
        try:
            return cls._time_to_minutes(start_time) < cls._time_to_minutes(end_time)
        except (ValueError, TypeError):
            return False

    @classmethod
    def sections_conflict(cls, sec_a_days, sec_a_start, sec_a_end, sec_b_days, sec_b_start, sec_b_end):
        days_a = set(d.strip().lower() for d in (sec_a_days or "").replace(",", "/").split("/") if d.strip())
        days_b = set(d.strip().lower() for d in (sec_b_days or "").replace(",", "/").split("/") if d.strip())
        if days_a and days_b and days_a.isdisjoint(days_b):
            return False
        try:
            a_start = cls._time_to_minutes(sec_a_start)
            a_end = cls._time_to_minutes(sec_a_end)
            b_start = cls._time_to_minutes(sec_b_start)
            b_end = cls._time_to_minutes(sec_b_end)
            return a_start < b_end and a_end > b_start
        except (ValueError, TypeError):
            return sec_a_start < sec_b_end and sec_a_end > sec_b_start
