from collections import OrderedDict
from flask import Blueprint, render_template, session
from repositories.repository_factory import RepositoryFactory
from models.entities import AcademicRules
from controllers.auth_controller import role_required

transcript_bp = Blueprint("transcript", __name__, url_prefix="/transcript")


@transcript_bp.route("/")
@role_required("student")
def view_transcript():
    student_id = session["user_id"]
    user_repo = RepositoryFactory.get_repository("user")
    enroll_repo = RepositoryFactory.get_repository("enrollment")

    student = user_repo.get_student_by_id(student_id)
    records = enroll_repo.get_student_transcript(student_id)

    # Group by semester and calculate each semester's GPA
    semesters = OrderedDict()
    for rec in records:
        semesters.setdefault(rec.semester, []).append(rec)

    semester_summaries = []
    for sem_name, sem_records in semesters.items():
        semester_summaries.append({
            "semester": sem_name,
            "records": sem_records,
            "gpa": AcademicRules.calculate_gpa(sem_records),
            "credits": sum(r.credit_hours for r in sem_records if r.status == "Passed"),
        })

    cgpa = AcademicRules.calculate_gpa(records)
    credit_limit = AcademicRules.credit_hour_limit(cgpa)

    return render_template(
        "transcript.html",
        student=student,
        semester_summaries=semester_summaries,
        cgpa=cgpa,
        credit_limit=credit_limit
    )
