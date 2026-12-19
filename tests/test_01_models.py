import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import Student, Course, Section


def test_student_and_course_models():
    s = Student(1, "Mazen", "Mohamed", "mazen@zewailcity.edu.eg", earned_credit_hours=6)
    c = Course(10, "CSAI 203 - Software Engineering", 3, admin_id=1)
    assert s.full_name == "Mazen Mohamed"
    assert c.credit_hours == 3


def test_section_seats_remaining():
    sec = Section(1, 10, "Fall 2026", 25, "B203", "10:00", "11:30", enrolled_count=20)
    assert sec.seats_remaining == 5
