import os
import sys
import mysql.connector
from mysql.connector import Error

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "src"))

from config import DB_CONFIG


def setup_database():
    schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        sql_script = f.read()

    conn_cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    try:
        conn = mysql.connector.connect(**conn_cfg)
        cursor = conn.cursor()
        for statement in sql_script.split(";"):
            stmt = statement.strip()
            if stmt:
                cursor.execute(stmt)
        conn.commit()
        cursor.close()
        conn.close()
        print("SUCCESS: Database 'course_planner' created and seeded!")
    except Error as e:
        print("ERROR setting up database:", e)
        print("Make sure XAMPP MySQL (or MySQL Server) is running and src/config.py matches your credentials.")


if __name__ == "__main__":
    setup_database()
