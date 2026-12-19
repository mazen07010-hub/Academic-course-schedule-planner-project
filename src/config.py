import os

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),  # Default for XAMPP is empty string ""
    "database": os.environ.get("DB_NAME", "course_planner"),
}

SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "csai203_academic_planner_secret_key")
