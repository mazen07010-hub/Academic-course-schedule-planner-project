import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app


def _create_reliability_app():
    app = create_app()
    app.debug = False
    app.config["TESTING"] = False
    app.config["PROPAGATE_EXCEPTIONS"] = False
    return app


def test_custom_404_error_page():
    app = _create_reliability_app()
    client = app.test_client()

    response = client.get("/this-route-does-not-exist")
    html = response.get_data(as_text=True)

    assert response.status_code == 404
    assert "404" in html
    assert "The requested page was not found." in html
    assert "Traceback" not in html


def test_db_connection_error_returns_503():
    app = _create_reliability_app()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Mazen"
        sess["role"] = "student"

    with patch(
        "controllers.course_controller.RepositoryFactory.get_repository",
        side_effect=ConnectionError("Cannot connect to MySQL database."),
    ):
        response = client.get("/courses/")

    html = response.get_data(as_text=True)
    assert response.status_code == 503
    assert "503" in html
    assert "Cannot connect to MySQL database." in html
    assert "Traceback" not in html


def test_internal_server_error_returns_500():
    app = _create_reliability_app()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Mazen"
        sess["role"] = "student"

    with patch(
        "controllers.course_controller.RepositoryFactory.get_repository",
        side_effect=RuntimeError("Simulated unexpected crash"),
    ):
        response = client.get("/courses/")

    html = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "500" in html
    assert "An internal error occurred. Verify MySQL is running and course_planner schema is loaded." in html
    assert "Simulated unexpected crash" not in html
    assert "Traceback" not in html


def test_app_remains_responsive_after_error():
    app = _create_reliability_app()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Mazen"
        sess["role"] = "student"

    with patch(
        "controllers.course_controller.RepositoryFactory.get_repository",
        side_effect=ConnectionError("Temporary database outage."),
    ):
        err_response = client.get("/courses/")
    assert err_response.status_code == 503

    help_response = client.get("/help")
    assert help_response.status_code == 200