import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from core.db_singleton import DatabaseConnection
from repositories.repository_factory import RepositoryFactory
from repositories.user_repository import UserRepository
from repositories.course_repository import CourseRepository
from repositories.section_repository import SectionRepository
from repositories.enrollment_repository import EnrollmentRepository


def test_factory_creates_correct_repositories():
    with patch.object(DatabaseConnection, "get_connection", return_value=MagicMock()):
        assert isinstance(RepositoryFactory.get_repository("user"), UserRepository)
        assert isinstance(RepositoryFactory.get_repository("course"), CourseRepository)
        assert isinstance(RepositoryFactory.get_repository("section"), SectionRepository)
        assert isinstance(RepositoryFactory.get_repository("enrollment"), EnrollmentRepository)


def test_factory_invalid_type_raises_value_error():
    try:
        RepositoryFactory.get_repository("invalid_entity")
        assert False, "Expected ValueError"
    except ValueError:
        assert True
