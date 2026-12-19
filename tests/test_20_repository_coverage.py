import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import Section
from repositories.course_repository import CourseRepository
from repositories.enrollment_repository import EnrollmentRepository
from repositories.repository_factory import RepositoryFactory
from repositories.section_repository import SectionRepository
from repositories.user_repository import (
    UserRepository,
    hash_password,
    validate_password_strength,
    verify_password,
)


def _mock_db():
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value = cursor
    return conn, cursor


# ---------------------------------------------------------------------------
# RepositoryFactory
# ---------------------------------------------------------------------------

def test_repository_factory_all_types_and_invalid():
    with patch("core.db_singleton.DatabaseConnection.get_connection", return_value=MagicMock()):
        assert isinstance(RepositoryFactory.get_repository("user"), UserRepository)
        assert isinstance(RepositoryFactory.get_repository("student"), UserRepository)
        assert isinstance(RepositoryFactory.get_repository("course"), CourseRepository)
        assert isinstance(RepositoryFactory.get_repository("section"), SectionRepository)
        assert isinstance(RepositoryFactory.get_repository("enrollment"), EnrollmentRepository)

    with pytest.raises(ValueError):
        RepositoryFactory.get_repository("unknown")


# ---------------------------------------------------------------------------
# CourseRepository
# ---------------------------------------------------------------------------

def test_course_repository_crud_and_require_db():
    conn, cursor = _mock_db()
    repo = CourseRepository(db_connection=conn)

    # get_all with search & prerequisites mapping
    cursor.fetchall.side_effect = [
        [
            {"course_id": 1, "course_name": "CSAI 101", "credit_hours": 3, "admin_id": 1},
            {"course_id": 2, "course_name": "CSAI 203", "credit_hours": 3, "admin_id": 1},
        ],
        [{"course_id": 2, "prereq_id": 1, "course_name": "CSAI 101"}],
    ]
    courses = repo.get_all(search="CSAI")
    assert len(courses) == 2
    assert courses[1].prerequisites == ["CSAI 101"]

    # get_by_id found & missing
    cursor.fetchone.side_effect = [
        {"course_id": 1, "course_name": "CSAI 101", "credit_hours": 3, "admin_id": 1},
        None,
    ]
    assert repo.get_by_id(1).course_name == "CSAI 101"
    assert repo.get_by_id(99) is None

    # create skips self-prereq and blank entries
    cursor.lastrowid = 10
    new_id = repo.create("CSAI 305", 3, admin_id=1, prerequisite_ids=[1, 10, None, ""])
    assert new_id == 10
    prereq_inserts = [c for c in cursor.execute.call_args_list if "INSERT IGNORE INTO prerequisites" in c[0][0]]
    assert len(prereq_inserts) == 1

    # delete
    repo.delete(10)
    assert conn.commit.call_count == 2

    # _require_db raises ConnectionError when unavailable
    with patch("repositories.course_repository.DatabaseConnection.get_connection", return_value=None):
        no_db_repo = CourseRepository()
        with pytest.raises(ConnectionError):
            no_db_repo.get_all()


# ---------------------------------------------------------------------------
# SectionRepository
# ---------------------------------------------------------------------------

def test_section_repository_queries_conflicts_and_updates():
    conn, cursor = _mock_db()
    repo = SectionRepository(db_connection=conn)
    sample_row = {
        "section_id": 1, "course_id": 1, "instructor_id": 1, "registrar_id": 1,
        "semester": "Fall 2026", "capacity": 25, "room": "B203", "days": "Sun/Tue",
        "start_time": "10:00", "end_time": "11:30", "course_name": "CSAI 203",
        "credit_hours": 3, "instructor_name": "Dr. Rakha", "enrolled_count": 5,
    }

    cursor.fetchall.return_value = [sample_row]
    assert len(repo.get_all(search="B203", semester="Fall 2026")) == 1
    assert len(repo.get_by_instructor(1)) == 1

    cursor.fetchone.side_effect = [sample_row, None]
    assert repo.get_by_id(1).section_id == 1
    assert repo.get_by_id(99) is None

    # create validation errors
    with pytest.raises(ValueError, match="Semester"):
        repo.create(1, 1, 1, "", 25, "B203", "Sun/Tue", "10:00", "11:30")
    with pytest.raises(ValueError, match="Room"):
        repo.create(1, 1, 1, "Fall 2026", 25, "", "Sun/Tue", "10:00", "11:30")
    with pytest.raises(ValueError, match="Days"):
        repo.create(1, 1, 1, "Fall 2026", 25, "B203", "", "10:00", "11:30")
    with pytest.raises(ValueError, match="End time"):
        repo.create(1, 1, 1, "Fall 2026", 25, "B203", "Sun/Tue", "12:00", "11:00")
    with pytest.raises(ValueError, match="Capacity"):
        repo.create(1, 1, 1, "Fall 2026", 0, "B203", "Sun/Tue", "10:00", "11:30")

    # create instructor conflict (different room, same instructor)
    cursor.fetchall.return_value = [
        {"section_id": 1, "room": "B203", "instructor_id": 1, "days": "Sun/Tue", "start_time": "10:00", "end_time": "11:30"}
    ]
    with pytest.raises(ValueError, match="Instructor already has"):
        repo.create(2, 1, 1, "Fall 2026", 25, "B204", "Tue/Thu", "11:00", "12:00")

    # update_time validation errors and not found
    with pytest.raises(ValueError, match="Days"):
        repo.update_time(1, "", "10:00", "11:30")
    with pytest.raises(ValueError, match="Start time"):
        repo.update_time(1, "Mon/Wed", "", "11:30")
    with pytest.raises(ValueError, match="End time"):
        repo.update_time(1, "Mon/Wed", "11:30", "10:00")

    cursor.fetchone.side_effect = None
    cursor.fetchone.return_value = None
    with pytest.raises(ValueError, match="not found"):
        repo.update_time(99, "Mon/Wed", "10:00", "11:30")

    # delete
    repo.delete(1)
    conn.commit.assert_called_once()

    with patch("repositories.section_repository.DatabaseConnection.get_connection", return_value=None):
        no_db_repo = SectionRepository()
        with pytest.raises(ConnectionError):
            no_db_repo.get_all()


# ---------------------------------------------------------------------------
# EnrollmentRepository
# ---------------------------------------------------------------------------

def test_enrollment_repository_full_coverage():
    conn, cursor = _mock_db()
    repo = EnrollmentRepository(db_connection=conn)

    enroll_row = {
        "enrollment_id": 1, "student_id": 1, "section_id": 1, "status": "Enrolled",
        "grade_mark": None, "grade_letter": None, "course_id": 1, "course_name": "CSAI 203",
        "credit_hours": 3, "room": "B203", "days": "Sun/Tue", "start_time": "10:00",
        "end_time": "11:30", "semester": "Fall 2026",
    }
    cursor.fetchall.return_value = [enroll_row]
    assert len(repo.get_student_timetable(1)) == 1
    assert len(repo.get_student_transcript(1)) == 1
    assert len(repo.get_section_enrollments(1)) == 1
    assert repo.get_registered_credit_hours(1) == 3
    assert repo.get_registered_credit_hours(1, semester="Fall 2026") == 3
    assert repo.get_registered_credit_hours(1, semester="Spring 2027") == 0

    # find_time_conflict (hit and miss)
    clash = Section(2, 2, "Fall 2026", 25, "B204", "10:30", "12:00", "Tue/Thu")
    no_clash = Section(3, 3, "Spring 2027", 25, "B204", "10:30", "12:00", "Tue/Thu")
    assert repo.find_time_conflict(1, clash) is not None
    assert repo.find_time_conflict(1, no_clash) is None

    # is_already_enrolled_or_passed
    cursor.fetchone.side_effect = [("Enrolled",), None]
    assert repo.is_already_enrolled_or_passed(1, 1) == "Enrolled"
    assert repo.is_already_enrolled_or_passed(1, 99) is None

    # get_missing_prerequisites empty branch
    cursor.fetchall.return_value = []
    assert repo.get_missing_prerequisites(1, 1) == []

    # get_best_grades_map ignores invalid letters and keeps highest
    cursor.fetchall.return_value = [(1, "C"), (1, "A-"), (2, "ZZ"), (1, "B")]
    assert repo.get_best_grades_map(1) == {1: "A-"}

    # enroll when section lookup returns empty still inserts & commits
    cursor.fetchall.return_value = []
    repo.enroll(1, 5)
    assert conn.commit.call_count == 1

    # drop
    repo.drop(1, 1)
    assert conn.commit.call_count == 2

    # assign_or_update_grade: Failed (F) and not found
    cursor.fetchone.side_effect = [{"student_id": 1}, {"total_earned": 0}]
    assert repo.assign_or_update_grade(1, 40) == ("F", "Failed")

    cursor.fetchone.side_effect = [None]
    with pytest.raises(ValueError, match="not found"):
        repo.assign_or_update_grade(99, 80)

    with patch("repositories.enrollment_repository.DatabaseConnection.get_connection", return_value=None):
        no_db_repo = EnrollmentRepository()
        with pytest.raises(ConnectionError):
            no_db_repo.get_student_timetable(1)


# ---------------------------------------------------------------------------
# UserRepository
# ---------------------------------------------------------------------------

def test_user_repository_auth_users_and_passwords():
    assert validate_password_strength("a1!")[0] is False
    assert validate_password_strength("12345!")[0] is False
    assert validate_password_strength("abcde!")[0] is False
    assert validate_password_strength("abc123")[0] is False
    assert validate_password_strength("Pass@123") == (True, None)

    pw_hash = hash_password("Pass@123")
    assert verify_password(pw_hash, "Pass@123") is True
    assert verify_password(pw_hash, "wrong") is False
    assert verify_password("legacy", "legacy") is True
    assert verify_password("", "legacy") is False

    conn, cursor = _mock_db()
    repo = UserRepository(db_connection=conn)

    # authenticate: invalid role, wrong pw, unverified, success
    assert repo.authenticate("a@b.edu", "x", "invalid")[0] is None
    cursor.fetchone.return_value = {"student_id": 1, "password": pw_hash, "is_verified": 1}
    assert repo.authenticate("a@b.edu", "wrong", "student")[0] is None
    cursor.fetchone.return_value = {"student_id": 1, "password": pw_hash, "is_verified": 0}
    assert "not verified" in repo.authenticate("a@b.edu", "Pass@123", "student")[1]
    cursor.fetchone.return_value = {"student_id": 1, "password": pw_hash, "is_verified": 1}
    user, err = repo.authenticate("a@b.edu", "Pass@123", "student")
    assert err is None and user["id"] == 1 and user["role"] == "student"

    # register_student duplicate & success
    cursor.fetchone.return_value = {"student_id": 1}
    assert "already exists" in repo.register_student("A", "", "B", "a@b.edu", "Pass@1")[1]
    cursor.fetchone.return_value = None
    code, err = repo.register_student("A", "", "B", "new@b.edu", "Pass@1")
    assert err is None and len(code) == 6

    # email_exists_in_role hit (admin is 2nd in TABLE_MAP)
    cursor.fetchone.side_effect = [None, {"admin_id": 1}]
    assert repo.email_exists_in_role("admin@b.edu", "student") == "admin"

    # create_user_account across all 4 roles + errors
    cursor.fetchone.side_effect = None
    cursor.fetchone.return_value = None
    assert repo.create_user_account("bad", "A", "", "B", "a@b.edu", "Pass@1")[0] is None
    assert repo.create_user_account("student", "A", "", "B", "a@b.edu", "weak")[0] is None

    cursor.fetchone.side_effect = [{"student_id": 1}]
    assert "already exists" in repo.create_user_account("student", "A", "", "B", "dup@b.edu", "Pass@1")[1]

    cursor.fetchone.side_effect = None
    cursor.fetchone.return_value = None
    cursor.lastrowid = 9
    for role in ("student", "instructor", "registrar", "admin"):
        uid, err = repo.create_user_account(role, "A", "", "B", f"{role}@b.edu", "Pass@1", department="CSAI")
        assert uid == 9 and err is None

    # get_all_users (all & filtered)
    cursor.fetchall.side_effect = [
        [{"id": 1, "first_name": "Ad", "middle_name": "", "last_name": "Min", "email": "a@b.edu", "is_verified": 1}],
        [{"id": 2, "first_name": "Re", "middle_name": "", "last_name": "G", "email": "r@b.edu", "is_verified": 1}],
        [{"id": 3, "first_name": "In", "middle_name": "", "last_name": "St", "email": "i@b.edu", "is_verified": 1, "department": "CSAI"}],
        [{"id": 4, "first_name": "St", "middle_name": "", "last_name": "Ud", "email": "s@b.edu", "is_verified": 1, "earned_credit_hours": 3}],
    ]
    assert len(repo.get_all_users()) == 4
    cursor.fetchall.side_effect = None
    cursor.fetchall.return_value = [
        {"id": 4, "first_name": "St", "middle_name": "", "last_name": "Ud", "email": "s@b.edu", "is_verified": 1, "earned_credit_hours": 3}
    ]
    assert len(repo.get_all_users("student")) == 1

    # verify_student_email
    cursor.fetchone.return_value = None
    assert repo.verify_student_email("x@b.edu", "123456")[0] is False
    cursor.fetchone.return_value = {"student_id": 1, "verification_code": "111111"}
    assert repo.verify_student_email("x@b.edu", "999999")[0] is False
    assert repo.verify_student_email("x@b.edu", "111111")[0] is True

    # get_user_profile invalid & valid
    assert repo.get_user_profile(1, "invalid") is None
    cursor.fetchone.return_value = {"student_id": 1, "password": pw_hash}
    assert repo.get_user_profile(1, "student")["role"] == "student"

    # change_password wrong current & success
    cursor.fetchone.return_value = {"student_id": 1, "password": pw_hash}
    assert repo.change_password(1, "student", "wrong", "NewPass@1")[0] is False
    assert repo.change_password(1, "student", "Pass@123", "NewPass@1")[0] is True

    # get_student_by_id & get_all_instructors
    cursor.fetchone.return_value = {"student_id": 1, "first_name": "Mazen", "last_name": "M", "email": "s@b.edu"}
    assert repo.get_student_by_id(1).first_name == "Mazen"
    cursor.fetchone.return_value = None
    assert repo.get_student_by_id(99) is None

    cursor.fetchall.return_value = [{"instructor_id": 1, "first_name": "M", "last_name": "Rakha", "email": "i@b.edu"}]
    assert len(repo.get_all_instructors()) == 1

    with patch("repositories.user_repository.DatabaseConnection.get_connection", return_value=None):
        no_db_repo = UserRepository()
        with pytest.raises(ConnectionError):
            no_db_repo.get_all_instructors()