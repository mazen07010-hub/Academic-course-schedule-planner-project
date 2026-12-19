import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app


def test_role_based_access_control_blocks_student_from_admin_action():
    app = create_app()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Mazen"
        sess["role"] = "student"

    response = client.post("/courses/create", data={"course_name": "HACK 101", "credit_hours": 3})
    assert response.status_code == 302  # Redirected with access denied
