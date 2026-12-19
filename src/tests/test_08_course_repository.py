import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.course_repository import CourseRepository


def test_course_repository_get_all_mocked():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.side_effect = [
        [{"course_id": 1, "course_name": "CSAI 203", "credit_hours": 3, "admin_id": 1}],
        []
    ]
    mock_conn.cursor.return_value = mock_cursor

    repo = CourseRepository(db_connection=mock_conn)
    courses = repo.get_all()
    assert len(courses) == 1
    assert courses[0].course_name == "CSAI 203"
