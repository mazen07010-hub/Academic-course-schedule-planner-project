from core.db_singleton import DatabaseConnection


class AuthRepository:
    ROLE_TABLES = {
        "student": ("student", "student_id"),
        "admin": ("administrator", "admin_id"),
        "registrar": ("registrar", "registrar_id"),
    }

    def __init__(self):
        self.db = DatabaseConnection().get_connection()

    def authenticate(self, email, password, role):
        if role not in self.ROLE_TABLES:
            return None
        table, id_col = self.ROLE_TABLES[role]
        cursor = self.db.cursor(dictionary=True)
        query = f"SELECT {id_col} AS id, first_name, last_name, email FROM {table} WHERE email=%s AND password=%s"
        cursor.execute(query, (email, password))
        user = cursor.fetchone()
        cursor.close()
        return user
