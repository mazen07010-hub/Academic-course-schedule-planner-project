import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import Enrollment, AcademicRules


def test_gpa_and_credit_hour_limit():
    enrollments = [
        Enrollment(1, 1, 1, status="Passed", grade_mark=94, grade_letter="A", credit_hours=3),
        Enrollment(2, 1, 2, status="Passed", grade_mark=83, grade_letter="B+", credit_hours=3),
    ]
    cgpa = AcademicRules.calculate_gpa(enrollments)
    assert cgpa == 3.65
    assert AcademicRules.credit_hour_limit(cgpa) == 21
    assert AcademicRules.credit_hour_limit(2.5) == 18
    assert AcademicRules.credit_hour_limit(1.7) == 12
    assert AcademicRules.credit_hour_limit(None) == 18
