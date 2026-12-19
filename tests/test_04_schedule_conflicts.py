import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from models.entities import AcademicRules


def test_schedule_conflict_detection():
    # Same day, overlapping time -> Conflict
    assert AcademicRules.sections_conflict("Sun/Tue", "10:00", "11:30", "Sun/Tue", "10:30", "12:00") is True
    # Different days, same time -> No conflict
    assert AcademicRules.sections_conflict("Sun/Tue", "10:00", "11:30", "Mon/Wed", "10:00", "11:30") is False
    # Same day, back-to-back -> No conflict
    assert AcademicRules.sections_conflict("Sun/Tue", "10:00", "11:30", "Sun/Tue", "11:30", "13:00") is False
