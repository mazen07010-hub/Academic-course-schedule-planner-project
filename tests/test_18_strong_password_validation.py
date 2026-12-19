import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from repositories.user_repository import UserRepository, hash_password, validate_password_strength


def test_fr24_strong_password_validation():
    # Direct validator checks: requires >= 4 chars, letter, digit, and non-whitespace special char
    for weak_pw in ("", "a1!", "abcdef", "123456", "!@#$%", "abc123", "abc!", "123!", "ab1 "):
        ok, err = validate_password_strength(weak_pw)
        assert ok is False and err, f"Expected '{weak_pw}' to be rejected"

    for strong_pw in ("P@1a", "Pass@123", "Zewail#2026"):
        ok, err = validate_password_strength(strong_pw)
        assert ok is True and err is None, f"Expected '{strong_pw}' to be accepted"

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    repo = UserRepository(db_connection=mock_conn)

    # register_student and create_user_account reject weak passwords without DB writes
    code, err = repo.register_student("Ali", "", "Hassan", "ali@zewailcity.edu.eg", "weakpass1")
    assert code is None and "special character" in err

    new_id, err = repo.create_user_account("student", "Ali", "", "Hassan", "ali@zewailcity.edu.eg", "12345!")
    assert new_id is None and "letter" in err
    mock_conn.commit.assert_not_called()

    # change_password rejects weak new password even when current password matches
    mock_cursor.fetchone.return_value = {
        "student_id": 1,
        "password": hash_password("old123"),
    }
    ok, msg = repo.change_password(1, "student", "old123", "newpass123")
    assert ok is False and "special character" in msg
    mock_conn.commit.assert_not_called()