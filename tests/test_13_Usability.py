import os
import sys
from unittest.mock import MagicMock, patch
import re

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app


def test_help_page_contains_user_manual_sections():
    app = create_app()
    client = app.test_client()

    response = client.get("/help")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "User Manual &amp; Help Center" in html
    assert "1. Student Guide" in html
    assert "2. Instructor Guide" in html
    assert "3. Registrar Guide" in html
    assert "4. Administrator Guide" in html
    assert "5. Account Profile" in html


def test_unauthenticated_navbar_and_login_form():
    app = create_app()
    client = app.test_client()

    response = client.get("/login")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert '<a href="/login">Login</a>' in html
    assert '<a href="/help">Help</a>' in html
    assert "/register" not in html
    assert "Sign In" in html
    assert 'name="role"' in html
    assert 'name="email"' in html
    assert 'name="password"' in html


def test_role_based_navbar_links():
    app = create_app()
    role_expectations = {
        "student": (
            ["Timetable &amp; Registration", "Transcript &amp; GPA", "Courses", "My Profile", "Logout", "Mazen (Student)"],
            ["Manage Users", "Manage Sections", "My Sections &amp; Grades"],
        ),
        "instructor": (
            ["My Sections &amp; Grades", "Courses", "My Profile", "Logout", "Mazen (Instructor)"],
            ["Manage Users", "Manage Sections", "Transcript &amp; GPA"],
        ),
        "registrar": (
            ["Manage Sections", "Courses", "My Profile", "Logout", "Mazen (Registrar)"],
            ["Manage Users", "My Sections &amp; Grades", "Transcript &amp; GPA"],
        ),
        "admin": (
            ["Manage Courses", "Manage Users", "View Sections", "My Profile", "Logout", "Mazen (Admin)"],
            ["My Sections &amp; Grades", "Transcript &amp; GPA"],
        ),
    }

    for role, (expected_items, forbidden_items) in role_expectations.items():
        client = app.test_client()
        with client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_name"] = "Mazen"
            sess["role"] = role

        response = client.get("/help")
        html = response.get_data(as_text=True)

        assert response.status_code == 200

        nav_match = re.search(r"<nav>(.*?)</nav>", html, re.DOTALL)
        assert nav_match is not None, "Navbar <nav> element not found"
        navbar_html = nav_match.group(1)

        for item in expected_items:
            assert item in navbar_html, f"Expected '{item}' in navbar for role '{role}'"
        for item in forbidden_items:
            assert item not in navbar_html, f"Did not expect '{item}' in navbar for role '{role}'"


def test_flash_feedback_messages():
    app = create_app()

    client_unauth = app.test_client()
    r_redirect = client_unauth.get("/courses/", follow_redirects=True)
    html_redirect = r_redirect.get_data(as_text=True)
    assert r_redirect.status_code == 200
    assert "flash-warning" in html_redirect
    assert "Please log in to access this page." in html_redirect

    client_student = app.test_client()
    with client_student.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Mazen"
        sess["role"] = "student"

    r_denied = client_student.post("/courses/create", data={"course_name": "HACK 101", "credit_hours": 3})
    assert r_denied.status_code == 302
    with client_student.session_transaction() as sess:
        flashes = sess.get("_flashes", [])
    assert ("danger", "Access denied: you do not have permission to perform this action.") in flashes

    mock_user_repo = MagicMock()
    mock_user_repo.authenticate.return_value = (None, "Invalid email or password.")

    client_login = app.test_client()
    with patch("controllers.auth_controller.RepositoryFactory.get_repository", return_value=mock_user_repo):
        r_fail = client_login.post(
            "/login",
            data={"email": "wrong@zewailcity.edu.eg", "password": "bad", "role": "student"},
        )
    html_fail = r_fail.get_data(as_text=True)
    assert r_fail.status_code == 200
    assert "flash-danger" in html_fail
    assert "Invalid email or password." in html_fail