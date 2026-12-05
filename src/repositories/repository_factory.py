from repositories.auth_repository import AuthRepository
from repositories.course_repository import CourseRepository
from repositories.section_repository import SectionRepository
from repositories.enrollment_repository import EnrollmentRepository


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type == "auth":
            return AuthRepository()
        elif entity_type == "course":
            return CourseRepository()
        elif entity_type == "section":
            return SectionRepository()
        elif entity_type == "enrollment":
            return EnrollmentRepository()
        raise ValueError(f"Unknown repository type: {entity_type}")
