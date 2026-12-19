import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import AcademicRules, Enrollment
from repositories.enrollment_repository import EnrollmentRepository


def test_fr21_enhance_course_grade():
    # Eligible to retake: B (3.0) or lower
    for letter in ("B", "B-", "C+", "C", "C-", "D+", "D", "F"):
        assert AcademicRules.can_retake_for_enhancement(letter) is True

    # Not eligible to retake: above B, empty, or invalid
    for letter in ("B+", "A-", "A", "", None, "Z"):
        assert AcademicRules.can_retake_for_enhancement(letter) is False

    # Best grade per course is selected from history
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
        (1, "C"),
        (1, "B"),
        (2, "A-"),
    ]
    mock_conn.cursor.return_value = mock_cursor

    repo = EnrollmentRepository(db_connection=mock_conn)
    assert repo.get_best_grade_for_course(student_id=1, course_id=1) == "B"
    assert repo.get_best_grade_for_course(student_id=1, course_id=2) == "A-"
    assert repo.get_best_grade_for_course(student_id=1, course_id=99) is None

    # GPA uses only the highest grade per course_id
    enrollments = [
        Enrollment(1, 1, 10, status="Passed", grade_mark=72, grade_letter="C", course_id=1, credit_hours=3),
        Enrollment(2, 1, 11, status="Passed", grade_mark=92, grade_letter="A", course_id=1, credit_hours=3),
        Enrollment(3, 1, 12, status="Passed", grade_mark=80, grade_letter="B", course_id=2, credit_hours=3),
    ]
    assert AcademicRules.calculate_gpa(enrollments) == 3.5
