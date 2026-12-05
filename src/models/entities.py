GRADE_POINTS = {
    "A": 4.0, "A-": 3.7,
    "B+": 3.3, "B": 3.0, "B-": 2.7,
    "C+": 2.3, "C": 2.0, "C-": 1.7,
    "D+": 1.3, "D": 1.0, "F": 0.0,
}

class AcademicCalculator:
    @staticmethod
    def calculate_gpa(passed_rows):
        total_points = 0.0
        total_credits = 0
        for row in passed_rows:
            letter = row.get("grade_letter")
            credits = row.get("credit_hours", 0)
            if letter in GRADE_POINTS:
                total_points += GRADE_POINTS[letter] * credits
                total_credits += credits
        return round(total_points / total_credits, 2) if total_credits > 0 else 0.0

    

    @staticmethod
    def max_credit_limit(gpa):
        if gpa >= 3.0:
            return 21
        elif gpa >= 2.0 or gpa == 0.0:
            return 18
        return 12