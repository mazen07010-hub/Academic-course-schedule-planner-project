import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.enrollment_repository import EnrollmentRepository


def test_missing_prerequisites_check():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.side_effect = [
        [
            {"prerequisite_course_id": 1, "course_name": "CSAI 101"},
            {"prerequisite_course_id": 6, "course_name": "MATH 101"},
        ],
        [{"course_id": 1}],
    ]
    mock_conn.cursor.return_value = mock_cursor

    repo = EnrollmentRepository(db_connection=mock_conn)
    missing = repo.get_missing_prerequisites(student_id=1, course_id=5)
    assert missing == ["MATH 101"]


def test_seat_availability_check():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(18,), (25,)]
    mock_conn.cursor.return_value = mock_cursor

    repo = EnrollmentRepository(db_connection=mock_conn)
    assert repo.has_seat_available(section_id=1, capacity=25) is True
    assert repo.has_seat_available(section_id=2, capacity=25) is False


def test_assign_or_update_grade_and_bounds():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [{"student_id": 1}, {"total_earned": 9}]
    mock_conn.cursor.return_value = mock_cursor

    repo = EnrollmentRepository(db_connection=mock_conn)
    letter, status = repo.assign_or_update_grade(enrollment_id=10, grade_mark=91.5)
    assert letter == "A"
    assert status == "Passed"
    mock_conn.commit.assert_called_once()

    # Out-of-range marks must raise ValueError
    for invalid_mark in (-1, 101):
        try:
            repo.assign_or_update_grade(enrollment_id=10, grade_mark=invalid_mark)
            assert False, f"Expected ValueError for mark {invalid_mark}"
        except ValueError:
            assert True
