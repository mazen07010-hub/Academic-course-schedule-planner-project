import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app
from models.entities import Course, Enrollment, Instructor, Section, Student


@pytest.fixture
def app():
    application = create_app()
    application.config.update(
        TESTING=False,
        DEBUG=False,
        PROPAGATE_EXCEPTIONS=False,
    )
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def _login_session(client, user_id=1, name="Mazen", role="student"):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["user_name"] = name
        sess["role"] = role


def _pop_flashes(client):
    with client.session_transaction() as sess:
        return list(sess.pop("_flashes", []))


# ---------------------------------------------------------------------------
# Auth & Dashboard (auth_controller.py)
# ---------------------------------------------------------------------------

def test_dashboard_redirects_by_role(client):
    assert "/login" in client.get("/").location

    expected_targets = {
        "admin": "/courses/",
        "registrar": "/sections/",
        "instructor": "/grades/",
        "student": "/registration/timetable",
    }
    for role, target in expected_targets.items():
        _login_session(client, user_id=1, name="User", role=role)
        resp = client.get("/")
        assert resp.status_code == 302
        assert target in resp.location


def test_login_success_and_failure(client):
    assert client.get("/login").status_code == 200

    mock_user_repo = MagicMock()
    mock_user_repo.authenticate.return_value = (
        {"id": 10, "first_name": "Mazen", "role": "student"},
        None,
    )
    with patch("controllers.auth_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        ok_resp = client.post(
            "/login",
            data={"email": "student@zewailcity.edu.eg", "password": "stud123", "role": "student"},
        )
    assert ok_resp.status_code == 302
    assert ok_resp.location.endswith("/")
    with client.session_transaction() as sess:
        assert sess["user_id"] == 10
        assert sess["user_name"] == "Mazen"
        assert sess["role"] == "student"

    mock_user_repo.authenticate.return_value = (None, "Invalid email or password.")
    with patch("controllers.auth_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        bad_resp = client.post(
            "/login",
            data={"email": "student@zewailcity.edu.eg", "password": "wrong", "role": "student"},
        )
    assert bad_resp.status_code == 200
    assert "Invalid email or password." in bad_resp.get_data(as_text=True)


def test_profile_and_password_change_and_logout(client):
    _login_session(client, user_id=1, name="Mazen", role="student")
    mock_user_repo = MagicMock()
    mock_user_repo.get_user_profile.return_value = {
        "id": 1,
        "first_name": "Mazen",
        "middle_name": "A",
        "last_name": "Mohamed",
        "email": "student@zewailcity.edu.eg",
        "role": "student",
        "earned_credit_hours": 12,
    }

    with patch("controllers.auth_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        page = client.get("/profile")
        assert page.status_code == 200
        assert "Mazen A Mohamed" in page.get_data(as_text=True)

        # Weak password blocked before calling repo.change_password
        r_weak = client.post(
            "/profile",
            data={"action": "change_password", "current_password": "old", "new_password": "weak"},
        )
        assert r_weak.status_code == 302
        mock_user_repo.change_password.assert_not_called()
        assert any(cat == "danger" and "number" in msg for cat, msg in _pop_flashes(client))

        # Strong password succeeds
        mock_user_repo.change_password.return_value = (True, "Password updated successfully.")
        r_ok = client.post(
            "/profile",
            data={"action": "change_password", "current_password": "old123", "new_password": "Strong@2026"},
        )
        assert r_ok.status_code == 302
        assert ("success", "Password updated successfully.") in _pop_flashes(client)

        # Wrong current password surfaces error
        mock_user_repo.change_password.return_value = (False, "Current password is incorrect.")
        r_fail = client.post(
            "/profile",
            data={"action": "change_password", "current_password": "bad", "new_password": "Strong@2026"},
        )
        assert r_fail.status_code == 302
        assert ("danger", "Current password is incorrect.") in _pop_flashes(client)

        # Unsupported profile edit action blocked
        r_name = client.post("/profile", data={"action": "change_name"})
        assert r_name.status_code == 302
        assert ("danger", "Changing profile names is not permitted.") in _pop_flashes(client)

    # Instructor profile renders department branch
    _login_session(client, user_id=2, name="Rakha", role="instructor")
    mock_user_repo.get_user_profile.return_value = {
        "id": 2,
        "first_name": "Mohamed",
        "middle_name": "",
        "last_name": "Rakha",
        "email": "rakha@zewailcity.edu.eg",
        "role": "instructor",
        "department": "CSAI",
    }
    with patch("controllers.auth_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        inst_page = client.get("/profile")
        assert inst_page.status_code == 200
        assert "CSAI" in inst_page.get_data(as_text=True)

    # Logout clears session
    r_logout = client.get("/logout")
    assert r_logout.status_code == 302
    assert "/login" in r_logout.location
    with client.session_transaction() as sess:
        assert "user_id" not in sess


# ---------------------------------------------------------------------------
# Admin Users (admin_controller.py)
# ---------------------------------------------------------------------------

def test_admin_manage_and_create_users(client):
    _login_session(client, user_id=1, name="Admin", role="student")
    denied = client.get("/admin/users")
    assert denied.status_code == 302
    assert denied.location.endswith("/")
    _pop_flashes(client)

    _login_session(client, user_id=1, name="Admin", role="admin")
    mock_user_repo = MagicMock()
    mock_user_repo.get_all_users.return_value = [
        {
            "id": 1,
            "role": "instructor",
            "role_label": "Instructor",
            "full_name": "Mohamed Rakha",
            "email": "rakha@zewailcity.edu.eg",
            "department": "CSAI",
            "is_verified": 1,
        },
        {
            "id": 2,
            "role": "student",
            "role_label": "Student",
            "full_name": "Mazen Mohamed",
            "email": "student@zewailcity.edu.eg",
            "earned_credit_hours": 6,
            "is_verified": 0,
        },
    ]

    with patch("controllers.admin_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        r_all = client.get("/admin/users")
        assert r_all.status_code == 200
        assert "Mohamed Rakha" in r_all.get_data(as_text=True)
        assert "Pending" in r_all.get_data(as_text=True)
        mock_user_repo.get_all_users.assert_called_with(None)

        client.get("/admin/users?role=instructor")
        mock_user_repo.get_all_users.assert_called_with("instructor")

        client.get("/admin/users?role=invalid_role")
        mock_user_repo.get_all_users.assert_called_with(None)

        # Validation branches
        client.post("/admin/users/create", data={"role": "hacker", "first_name": "A", "last_name": "B", "email": "a@b.edu", "password": "Pass@1"})
        assert any("valid role" in msg for _, msg in _pop_flashes(client))

        client.post("/admin/users/create", data={"role": "student", "first_name": "A", "last_name": "B", "email": "bad-email", "password": "Pass@1"})
        assert any("valid first name" in msg for _, msg in _pop_flashes(client))

        client.post("/admin/users/create", data={"role": "student", "first_name": "A", "last_name": "B", "email": "a@b.edu", "password": "abc123"})
        assert any("special character" in msg for _, msg in _pop_flashes(client))

        # Repo error branch
        mock_user_repo.create_user_account.return_value = (None, "An account with this email already exists (Student).")
        client.post("/admin/users/create", data={"role": "student", "first_name": "A", "last_name": "B", "email": "a@b.edu", "password": "Pass@1"})
        assert any("already exists" in msg for _, msg in _pop_flashes(client))

        # Success branches (student & admin)
        mock_user_repo.create_user_account.return_value = (15, None)
        client.post("/admin/users/create", data={"role": "student", "first_name": "Ali", "last_name": "Hassan", "email": "ali@zewailcity.edu.eg", "password": "Pass@1"})
        assert any("Student account" in msg and "#15" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        mock_user_repo.create_user_account.return_value = (4, None)
        client.post("/admin/users/create", data={"role": "admin", "first_name": "Sara", "last_name": "Adel", "email": "sara@zewailcity.edu.eg", "password": "Pass@1"})
        assert any("Administrator account" in msg and "#4" in msg for cat, msg in _pop_flashes(client) if cat == "success")


# ---------------------------------------------------------------------------
# Courses (course_controller.py)
# ---------------------------------------------------------------------------

def test_course_list_search_create_delete(client):
    _login_session(client, user_id=1, name="Admin", role="admin")
    mock_course_repo = MagicMock()
    courses = [Course(1, "CSAI 101", 3, admin_id=1, prerequisites=[])]
    mock_course_repo.get_all.return_value = courses

    with patch("controllers.course_controller.RepositoryFactory.get_repository", return_value=mock_course_repo):
        r_list = client.get("/courses/")
        assert r_list.status_code == 200
        assert "CSAI 101" in r_list.get_data(as_text=True)

        r_search = client.get("/courses/?q=CSAI")
        assert r_search.status_code == 200
        assert mock_course_repo.get_all.call_count == 3  # 1 from list + 2 from search

        r_empty = client.post("/courses/create", data={"course_name": "   ", "credit_hours": "3"})
        assert r_empty.status_code == 302
        assert ("danger", "Course name is required.") in _pop_flashes(client)

        r_create = client.post(
            "/courses/create",
            data={"course_name": "CSAI 305", "credit_hours": "3", "prerequisite_ids": ["1"]},
        )
        assert r_create.status_code == 302
        mock_course_repo.create.assert_called_once_with("CSAI 305", 3, 1, ["1"])
        _pop_flashes(client)

        r_delete = client.post("/courses/delete/5")
        assert r_delete.status_code == 302
        mock_course_repo.delete.assert_called_once_with(5)


# ---------------------------------------------------------------------------
# Sections (section_controller.py — FR23 & FR25)
# ---------------------------------------------------------------------------

def test_sections_list_create_edit_delete(client):
    mock_sec_repo = MagicMock()
    mock_course_repo = MagicMock()
    mock_user_repo = MagicMock()
    mock_sec_repo.get_all.return_value = [
        Section(
            section_id=1, course_id=1, semester="Fall 2026", capacity=25, room="B203",
            start_time="10:00", end_time="11:30", days="Mon", course_name="CSAI 203",
            credit_hours=3, instructor_name="Mohamed Rakha", enrolled_count=10,
        )
    ]
    mock_course_repo.get_all.return_value = [Course(1, "CSAI 203", 3)]
    mock_user_repo.get_all_instructors.return_value = [
        Instructor(1, "Mohamed", "Rakha", "rakha@zewailcity.edu.eg")
    ]
    repos = {"section": mock_sec_repo, "course": mock_course_repo, "user": mock_user_repo}

    with patch("controllers.section_controller.RepositoryFactory.get_repository", side_effect=lambda k: repos[k]):
        _login_session(client, user_id=2, name="Student", role="student")
        r_view = client.get("/sections/")
        assert r_view.status_code == 200
        assert "Update Time" not in r_view.get_data(as_text=True)

        _login_session(client, user_id=1, name="Reg", role="registrar")
        r_reg = client.get("/sections/?q=B203")
        assert r_reg.status_code == 200
        assert "Update Time" in r_reg.get_data(as_text=True)
        assert '<option value="Mon" selected>Mon</option>' in r_reg.get_data(as_text=True)

        # Create validation errors
        client.post("/sections/create", data={
            "course_id": "1", "semester": "Fall 2026", "capacity": "abc",
            "room": "B203", "days": "Sun/Tue", "start_time": "10:00", "end_time": "11:30",
        })
        assert any("whole number" in msg for _, msg in _pop_flashes(client))

        client.post("/sections/create", data={
            "course_id": "1", "semester": "Fall 2026", "capacity": "25",
            "room": "B203", "days": "Sun/Tue", "start_time": "12:00", "end_time": "10:00",
        })
        assert any("End time must be after start time." in msg for _, msg in _pop_flashes(client))

        mock_sec_repo.create.side_effect = ValueError("Hall 'B203' is already booked by Section #1.")
        client.post("/sections/create", data={
            "course_id": "1", "instructor_id": "1", "semester": "Fall 2026", "capacity": "25",
            "room": "B203", "days": "Sun/Tue", "start_time": "10:30", "end_time": "12:00",
        })
        assert any("already booked" in msg for _, msg in _pop_flashes(client))

        mock_sec_repo.create.side_effect = None
        client.post("/sections/create", data={
            "course_id": "1", "instructor_id": "1", "semester": "Fall 2026", "capacity": "25",
            "room": "B204", "days": "Mon/Wed", "start_time": "10:00", "end_time": "11:30",
        })
        assert any("added successfully" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        # Edit section time (FR25)
        client.post("/sections/edit/1", data={"days": "Thu", "start_time": "11:00", "end_time": "11:00"})
        assert any("End time must be after start time." in msg for _, msg in _pop_flashes(client))

        mock_sec_repo.update_time.side_effect = ValueError("Hall 'B203' is already booked by Section #2.")
        client.post("/sections/edit/1", data={"days": "Mon/Wed", "start_time": "09:30", "end_time": "11:00"})
        assert any("already booked" in msg for _, msg in _pop_flashes(client))

        mock_sec_repo.update_time.side_effect = None
        client.post("/sections/edit/1", data={"days": "Thu", "start_time": "14:00", "end_time": "15:30"})
        mock_sec_repo.update_time.assert_called_with(section_id=1, days="Thu", start_time="14:00", end_time="15:30")
        assert any("schedule updated" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        # Delete section
        r_del = client.post("/sections/delete/1")
        assert r_del.status_code == 302
        mock_sec_repo.delete.assert_called_once_with(1)


# ---------------------------------------------------------------------------
# Registration & Timetable (registration_controller.py — FR21 & FR22)
# ---------------------------------------------------------------------------

def test_timetable_and_enrollment_branches(client):
    _login_session(client, user_id=1, name="Mazen", role="student")
    mock_enroll = MagicMock()
    mock_sec = MagicMock()
    repos = {"enrollment": mock_enroll, "section": mock_sec}

    mock_enroll.get_student_timetable.return_value = [
        Enrollment(
            1, 1, 3, status="Enrolled", course_id=3, course_name="CSAI 203",
            credit_hours=3, room="B203", days="Sun/Tue", start_time="10:00",
            end_time="11:30", semester="Fall 2026",
        )
    ]
    mock_enroll.get_student_transcript.return_value = [
        Enrollment(2, 1, 1, status="Passed", grade_mark=68, grade_letter="C", course_id=1, credit_hours=3),
        Enrollment(3, 1, 2, status="Passed", grade_mark=88, grade_letter="A-", course_id=2, credit_hours=3),
    ]
    mock_enroll.get_best_grades_map.return_value = {1: "C", 2: "A-", 4: "F"}
    mock_sec.get_all.return_value = [
        Section(3, 3, "Fall 2026", 25, "B203", "10:00", "11:30", "Sun/Tue", course_name="CSAI 203", credit_hours=3, enrolled_count=5),
        Section(4, 3, "Fall 2026", 25, "B204", "12:00", "13:30", "Mon/Wed", course_name="CSAI 203", credit_hours=3, enrolled_count=5),
        Section(5, 1, "Fall 2026", 25, "B101", "09:00", "10:30", "Thu", course_name="CSAI 101", credit_hours=3, enrolled_count=5),
        Section(6, 2, "Fall 2026", 25, "B102", "11:00", "12:30", "Thu", course_name="CSAI 102", credit_hours=3, enrolled_count=5),
        Section(7, 4, "Fall 2026", 25, "B103", "13:00", "14:30", "Thu", course_name="MATH 101", credit_hours=3, enrolled_count=5),
        Section(8, 5, "Fall 2026", 25, "B104", "15:00", "16:30", "Thu", course_name="CSAI 301", credit_hours=3, enrolled_count=5),
    ]

    with patch("controllers.registration_controller.RepositoryFactory.get_repository", side_effect=lambda k: repos[k]):
        tt = client.get("/registration/timetable")
        assert tt.status_code == 200
        html = tt.get_data(as_text=True)
        assert "Registered" in html
        assert "Enrolled (#3)" in html
        assert "Enhance (C)" in html
        assert "Retake (F)" in html
        assert "Passed (A-)" in html
        assert ">Register<" in html

        # 1. Non-existent section
        mock_sec.get_by_id.return_value = None
        client.post("/registration/enroll/999")
        assert any("does not exist" in msg for _, msg in _pop_flashes(client))

        target_sec = Section(8, 5, "Fall 2026", 25, "B104", "15:00", "16:30", "Thu", course_name="CSAI 301", credit_hours=3)
        mock_sec.get_by_id.return_value = target_sec

        # 2. Already enrolled (with and without section ID)
        mock_enroll.is_already_enrolled_or_passed.return_value = "Enrolled"
        mock_enroll.get_enrolled_section_for_course.return_value = 3
        client.post("/registration/enroll/8")
        assert any("Section #3" in msg for _, msg in _pop_flashes(client))

        mock_enroll.get_enrolled_section_for_course.return_value = None
        client.post("/registration/enroll/8")
        assert any("already enrolled" in msg for _, msg in _pop_flashes(client))

        # 3. Already passed with A- -> blocked
        mock_enroll.is_already_enrolled_or_passed.return_value = "Passed"
        mock_enroll.get_best_grade_for_course.return_value = "A-"
        client.post("/registration/enroll/8")
        assert any("B or lower" in msg for _, msg in _pop_flashes(client))

        # 4. Already passed with C -> enhancement allowed
        mock_enroll.get_best_grade_for_course.return_value = "C"
        mock_enroll.get_missing_prerequisites.return_value = []
        mock_enroll.has_seat_available.return_value = True
        mock_enroll.find_time_conflict.return_value = None
        mock_enroll.get_registered_credit_hours.return_value = 3
        client.post("/registration/enroll/8")
        assert any("Registered to enhance" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        # 5. Missing prerequisites
        mock_enroll.is_already_enrolled_or_passed.return_value = None
        mock_enroll.get_missing_prerequisites.return_value = ["MATH 101"]
        client.post("/registration/enroll/8")
        assert any("MATH 101" in msg for _, msg in _pop_flashes(client))

        # 6. No seats available
        mock_enroll.get_missing_prerequisites.return_value = []
        mock_enroll.has_seat_available.return_value = False
        client.post("/registration/enroll/8")
        assert any("no seats remaining" in msg for _, msg in _pop_flashes(client))

        # 7. Schedule conflict
        mock_enroll.has_seat_available.return_value = True
        mock_enroll.find_time_conflict.return_value = Enrollment(
            1, 1, 3, course_name="CSAI 203", days="Sun/Tue", start_time="10:00", end_time="11:30"
        )
        client.post("/registration/enroll/8")
        assert any("Schedule Conflict" in msg for _, msg in _pop_flashes(client))

        # 8. Credit hour limit exceeded
        mock_enroll.find_time_conflict.return_value = None
        mock_enroll.get_registered_credit_hours.return_value = 16  # 16 + 3 > 18
        client.post("/registration/enroll/8")
        assert any("credit hour limit of 18 cr" in msg for _, msg in _pop_flashes(client))

        # 9. Repository ValueError guard
        mock_enroll.get_registered_credit_hours.return_value = 3
        mock_enroll.enroll.side_effect = ValueError("Cannot register: already enrolled in Section #3.")
        client.post("/registration/enroll/8")
        assert any("Section #3" in msg for cat, msg in _pop_flashes(client) if cat == "danger")

        # 10. Normal success
        mock_enroll.enroll.side_effect = None
        client.post("/registration/enroll/8")
        assert any("Successfully registered" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        # 11. Drop enrollment
        r_drop = client.post("/registration/drop/1")
        assert r_drop.status_code == 302
        mock_enroll.drop.assert_called_once_with(1, 1)


# ---------------------------------------------------------------------------
# Grades (grade_controller.py)
# ---------------------------------------------------------------------------

def test_instructor_grades_panel_and_submission(client):
    _login_session(client, user_id=2, name="Rakha", role="instructor")
    mock_sec = MagicMock()
    mock_enroll = MagicMock()
    repos = {"section": mock_sec, "enrollment": mock_enroll}

    sec1 = Section(1, 1, "Fall 2026", 25, "B203", "10:00", "11:30", "Sun/Tue", course_name="CSAI 203")
    sec2 = Section(2, 2, "Fall 2026", 25, "B204", "12:00", "13:30", "Mon/Wed", course_name="CSAI 102")
    mock_sec.get_by_instructor.return_value = [sec1, sec2]
    mock_enroll.get_section_enrollments.return_value = [
        Enrollment(10, 1, 1, status="Enrolled", student_name="Mazen Mohamed", student_email="s@zewailcity.edu.eg")
    ]

    with patch("controllers.grade_controller.RepositoryFactory.get_repository", side_effect=lambda k: repos[k]):
        r_default = client.get("/grades/")
        assert r_default.status_code == 200
        assert "Mazen Mohamed" in r_default.get_data(as_text=True)
        mock_enroll.get_section_enrollments.assert_called_with(1)

        r_sel = client.get("/grades/?section_id=2")
        assert r_sel.status_code == 200
        mock_enroll.get_section_enrollments.assert_called_with(2)

        # No assigned sections branch
        mock_sec.get_by_instructor.return_value = []
        r_none = client.get("/grades/")
        assert r_none.status_code == 200
        assert "no assigned sections" in r_none.get_data(as_text=True)

        # Valid grade submission
        mock_enroll.assign_or_update_grade.return_value = ("A-", "Passed")
        r_ok = client.post("/grades/submit/10", data={"section_id": "1", "grade_mark": "88"})
        assert r_ok.status_code == 302
        assert "section_id=1" in r_ok.location
        assert any("88/100 (A- - Passed)" in msg for cat, msg in _pop_flashes(client) if cat == "success")

        # Invalid non-numeric grade
        r_bad = client.post("/grades/submit/10", data={"section_id": "1", "grade_mark": "abc"})
        assert r_bad.status_code == 302
        assert any(cat == "danger" for cat, _ in _pop_flashes(client))


# ---------------------------------------------------------------------------
# Transcript (transcript_controller.py)
# ---------------------------------------------------------------------------

def test_transcript_multi_semester_and_empty(client):
    _login_session(client, user_id=1, name="Mazen", role="student")
    mock_user = MagicMock()
    mock_enroll = MagicMock()
    repos = {"user": mock_user, "enrollment": mock_enroll}

    mock_user.get_student_by_id.return_value = Student(
        1, "Mazen", "Mohamed", "student@zewailcity.edu.eg", earned_credit_hours=6
    )
    mock_enroll.get_student_transcript.return_value = [
        Enrollment(1, 1, 1, status="Passed", grade_mark=91, grade_letter="A", course_id=1, course_name="CSAI 101", credit_hours=3, semester="Fall 2025"),
        Enrollment(2, 1, 2, status="Passed", grade_mark=78, grade_letter="B", course_id=2, course_name="MATH 101", credit_hours=3, semester="Spring 2026"),
        Enrollment(3, 1, 3, status="Failed", grade_mark=40, grade_letter="F", course_id=3, course_name="PHYS 101", credit_hours=3, semester="Spring 2026"),
    ]

    with patch("controllers.transcript_controller.RepositoryFactory.get_repository", side_effect=lambda k: repos[k]):
        r_full = client.get("/transcript/")
        assert r_full.status_code == 200
        html = r_full.get_data(as_text=True)
        assert "Fall 2025" in html
        assert "Spring 2026" in html
        assert "2.33" in html  # (4.0*3 + 3.0*3 + 0.0*3) / 9

        mock_enroll.get_student_transcript.return_value = []
        r_empty = client.get("/transcript/")
        assert r_empty.status_code == 200
        assert "No graded courses available" in r_empty.get_data(as_text=True)
