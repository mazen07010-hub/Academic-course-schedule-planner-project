from repositories.user_repository import UserRepository
from repositories.course_repository import CourseRepository
from repositories.section_repository import SectionRepository
from repositories.enrollment_repository import EnrollmentRepository


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type in ("user", "student"):
            return UserRepository()
        elif entity_type == "course":
            return CourseRepository()
        elif entity_type == "section":
            return SectionRepository()
        elif entity_type == "enrollment":
            return EnrollmentRepository()
        else:
            raise ValueError(f"Unknown repository type: {entity_type}")
