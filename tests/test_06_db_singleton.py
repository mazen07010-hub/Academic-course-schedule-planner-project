import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from core.db_singleton import DatabaseConnection


def test_singleton_database_connection_same_instance():
    db1 = DatabaseConnection()
    db2 = DatabaseConnection()
    assert db1 is db2
