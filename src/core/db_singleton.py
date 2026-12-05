import os
import mysql.connector
from mysql.connector import Error


class DatabaseConnection:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
            cls._instance.connection = None
        return cls._instance

    def _connect(self):
        try:
            self.connection = mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD", ""),  # Set your MySQL password
                database=os.getenv("DB_NAME", "course_planner"),
            )
            print("Connected to MySQL successfully.")
        except Error as e:
            print("ERROR connecting to MySQL:", e)
            self.connection = None

    def get_connection(self):
        if self.connection is None or not self.connection.is_connected():
            self._connect()
        return self.connection
