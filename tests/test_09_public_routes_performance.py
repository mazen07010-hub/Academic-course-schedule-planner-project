import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from app import create_app


def test_public_routes_and_performance():
    app = create_app()
    client = app.test_client()

    start = time.time()
    r_login = client.get("/login")
    r_help = client.get("/help")
    elapsed = time.time() - start

    assert r_login.status_code == 200
    assert r_help.status_code == 200
    assert elapsed < 2.0
