import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import AcademicRules


def test_mark_to_letter_grade():
    assert AcademicRules.mark_to_letter(95) == "A"
    assert AcademicRules.mark_to_letter(86) == "A-"
    assert AcademicRules.mark_to_letter(83) == "B+"
    assert AcademicRules.mark_to_letter(70) == "C+"
    assert AcademicRules.mark_to_letter(45) == "F"
