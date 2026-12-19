import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.user_repository import hash_password, verify_password


def test_password_hashing_and_verification():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password(hashed, "secret123") is True
    assert verify_password(hashed, "wrongpass") is False
