from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from models.entities import AcademicRules
from controllers.auth_controller import role_required

registration_bp = Blueprint("registration", __name__, url_prefix="/registration")


@registration_bp.route("/timetable")
@role_required("student")
def timetable():
    student_id = session["user_id"]
    search = request.args.get("q", "").strip()

    enroll_repo = RepositoryFactory.get_repository("enrollment")
    sec_repo = RepositoryFactory.get_repository("section")

    enrollments = enroll_repo.get_student_timetable(student_id)
    transcript = enroll_repo.get_student_transcript(student_id)
    cgpa = AcademicRules.calculate_gpa(transcript)
    credit_limit = AcademicRules.credit_hour_limit(cgpa)
    registered_credits = sum(e.credit_hours for e in enrollments)

    available_sections = sec_repo.get_all(search=search)

    return render_template(
        "timetable.html",
        enrollments=enrollments,
        sections=available_sections,
        cgpa=cgpa,
        credit_limit=credit_limit,
        registered_credits=registered_credits,
        search=search
    )


@registration_bp.route("/enroll/<int:section_id>", methods=["POST"])
@role_required("student")
def enroll(section_id):
    student_id = session["user_id"]
    enroll_repo = RepositoryFactory.get_repository("enrollment")
    sec_repo = RepositoryFactory.get_repository("section")
    section = sec_repo.get_by_id(section_id)

    if not section:
        flash("Selected section does not exist.", "danger")
        return redirect(url_for("registration.timetable"))


    existing = enroll_repo.is_already_enrolled_or_passed(student_id, section.course_id)
    if existing == "Enrolled":
        flash(f"You are already enrolled in {section.course_name}.", "warning")
        return redirect(url_for("registration.timetable"))
    if existing == "Passed":
        flash(f"You have already passed {section.course_name}.", "warning")
        return redirect(url_for("registration.timetable"))


    missing_prereqs = enroll_repo.get_missing_prerequisites(student_id, section.course_id)
    if missing_prereqs:
        flash(
            f"Cannot register: missing required prerequisite(s): {', '.join(missing_prereqs)}.",
            "danger"
        )
        return redirect(url_for("registration.timetable"))


    if not enroll_repo.has_seat_available(section_id, section.capacity):
        flash(f"Cannot register: no seats remaining in {section.course_name} (Section #{section_id}).", "danger")
        return redirect(url_for("registration.timetable"))


    conflict = enroll_repo.find_time_conflict(student_id, section)
    if conflict:
        flash(
            f"Schedule Conflict with {conflict.course_name} ({conflict.days} {conflict.start_time}-{conflict.end_time}). "
            f"Please choose another section or contact your Academic Advisor to resolve this conflict.",
            "danger"
        )
        return redirect(url_for("registration.timetable"))


    transcript = enroll_repo.get_student_transcript(student_id)
    cgpa = AcademicRules.calculate_gpa(transcript)
    credit_limit = AcademicRules.credit_hour_limit(cgpa)
    current_credits = enroll_repo.get_registered_credit_hours(student_id, semester=section.semester)
    new_total = current_credits + (section.credit_hours or 0)

    if new_total > credit_limit:
        flash(
            f"Cannot register: registering adds {section.credit_hours} cr (total {new_total} cr), "
            f"exceeding your GPA-based credit hour limit of {credit_limit} cr.",
            "danger"
        )
        return redirect(url_for("registration.timetable"))

    enroll_repo.enroll(student_id, section_id)
    flash(f"Successfully registered for {section.course_name} ({section.days} {section.start_time}-{section.end_time})!", "success")
    return redirect(url_for("registration.timetable"))


@registration_bp.route("/drop/<int:enrollment_id>", methods=["POST"])
@role_required("student")
def drop(enrollment_id):
    student_id = session["user_id"]
    enroll_repo = RepositoryFactory.get_repository("enrollment")
    enroll_repo.drop(enrollment_id, student_id)
    flash("Course section dropped from your timetable.", "info")
    return redirect(url_for("registration.timetable"))