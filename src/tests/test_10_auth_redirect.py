import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app


def test_protected_route_redirects_unauthenticated_user():
    app = create_app()
    client = app.test_client()
    response = client.get("/courses/")
    assert response.status_code == 302
    assert "/login" in response.location
