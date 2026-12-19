import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.enrollment_repository import EnrollmentRepository


def test_fr22_register_one_section_per_course():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    repo = EnrollmentRepository(db_connection=mock_conn)

    # Check active section lookup and enrolled course set
    mock_cursor.fetchall.side_effect = [
        [(3,)],
        [(1,), (3,)],
    ]
    assert repo.get_enrolled_section_for_course(student_id=1, course_id=2) == 3
    assert repo.get_enrolled_course_ids(student_id=1) == {1, 3}

    # Attempting to enroll in another section of the same course raises ValueError without committing
    mock_cursor.fetchall.side_effect = [
        [(2,)],  # section #4 belongs to course #2
        [(3,)],  # student is already enrolled in section #3 of course #2
    ]
    try:
        repo.enroll(student_id=1, section_id=4)
        assert False, "Expected ValueError when registering in a second section of the same course"
    except ValueError as e:
        assert "Section #3" in str(e)
    mock_conn.commit.assert_not_called()

    # Enrolling when not currently in any section of that course succeeds and commits
    mock_cursor.fetchall.side_effect = [
        [(5,)],  # section #9 belongs to course #5
        [],      # no existing active enrollment in course #5
    ]
    repo.enroll(student_id=1, section_id=9)
    mock_conn.commit.assert_called_once()