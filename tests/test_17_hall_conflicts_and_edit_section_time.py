import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.section_repository import SectionRepository


def test_fr23_and_fr25_hall_conflicts_and_edit_section_time():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.lastrowid = 10
    mock_conn.cursor.return_value = mock_cursor
    repo = SectionRepository(db_connection=mock_conn)

    # FR23: Same hall (case/whitespace insensitive) + partial day overlap + overlapping time -> blocked
    existing_sections = [
        {
            "section_id": 1,
            "room": "B203",
            "instructor_id": 1,
            "days": "Sun/Tue",
            "start_time": "10:00",
            "end_time": "11:30",
        }
    ]
    mock_cursor.fetchall.return_value = existing_sections
    try:
        repo.create(
            course_id=3,
            instructor_id=2,
            registrar_id=1,
            semester="Fall 2026",
            capacity=25,
            room=" b203 ",
            days="Tue/Thu",
            start_time="11:00",
            end_time="12:30",
        )
        assert False, "Expected ValueError for overlapping hall booking"
    except ValueError as e:
        assert "already booked" in str(e)
    mock_conn.commit.assert_not_called()

    # FR23: Back-to-back time in same hall with different instructor -> allowed
    new_id = repo.create(
        course_id=4,
        instructor_id=2,
        registrar_id=1,
        semester="Fall 2026",
        capacity=25,
        room="B203",
        days="Sun/Tue",
        start_time="11:30",
        end_time="13:00",
    )
    assert new_id == 10
    assert mock_conn.commit.call_count == 1

    # FR25: Reject invalid time range (end before or equal to start)
    try:
        repo.update_time(section_id=1, days="Sun/Tue", start_time="12:00", end_time="10:30")
        assert False, "Expected ValueError for invalid time range"
    except ValueError as e:
        assert "End time must be after start time" in str(e)

    # FR25: Reject edit when new time conflicts with another section in the same hall
    mock_cursor.fetchone.return_value = {
        "section_id": 1,
        "room": "B203",
        "instructor_id": 1,
        "semester": "Fall 2026",
        "days": "Sun/Tue",
        "start_time": "10:00",
        "end_time": "11:30",
    }
    mock_cursor.fetchall.return_value = [
        {
            "section_id": 2,
            "room": "B203",
            "instructor_id": 2,
            "days": "Mon/Wed",
            "start_time": "09:00",
            "end_time": "10:30",
        }
    ]
    try:
        repo.update_time(section_id=1, days="Mon/Wed", start_time="09:30", end_time="11:00")
        assert False, "Expected ValueError for hall conflict on edit"
    except ValueError as e:
        assert "Section #2" in str(e)
    assert mock_conn.commit.call_count == 1

    # FR25: Valid edit updates section and excludes itself from conflict query
    mock_cursor.fetchall.return_value = []
    repo.update_time(section_id=1, days="Thu", start_time="14:00", end_time="15:30")
    assert mock_conn.commit.call_count == 2
    conflict_call = [c for c in mock_cursor.execute.call_args_list if "section_id != %s" in c[0][0]][-1]
    assert conflict_call[0][1] == ("Fall 2026", 1)