from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from models.entities import AcademicCalculator

registration_bp = Blueprint("registration", __name__, url_prefix="/student")


@registration_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "student":
        return redirect(url_for("auth.login"))

    student_id = session["user_id"]
    search = request.args.get("q", "").strip()

    section_repo = RepositoryFactory.get_repository("section")
    enroll_repo = RepositoryFactory.get_repository("enrollment")

    sections = section_repo.get_all(search=search or None)
    timetable = enroll_repo.get_student_timetable(student_id)
    transcript = enroll_repo.get_student_transcript(student_id)

    gpa = AcademicCalculator.calculate_gpa(transcript)
    credit_limit = AcademicCalculator.max_credit_limit(gpa)
    current_credits = sum(item["credit_hours"] for item in timetable)

    return render_template(
        "student_dashboard.html",
        sections=sections,
        timetable=timetable,
        transcript=transcript,
        gpa=gpa,
        credit_limit=credit_limit,
        current_credits=current_credits,
        search=search,
    )


@registration_bp.route("/register/<int:section_id>", methods=["POST"])
def register_section(section_id):
    if session.get("role") != "student":
        return redirect(url_for("auth.login"))

    student_id = session["user_id"]
    section_repo = RepositoryFactory.get_repository("section")
    enroll_repo = RepositoryFactory.get_repository("enrollment")

    section = section_repo.get_by_id(section_id)
    if not section:
        flash("Section not found.", "danger")
        return redirect(url_for("registration.dashboard"))

    timetable = enroll_repo.get_student_timetable(student_id)
    transcript = enroll_repo.get_student_transcript(student_id)

    # 1. Check duplicate course registration
    if any(t["course_id"] == section.course_id for t in timetable):
        flash("You are already enrolled in this course.", "danger")
        return redirect(url_for("registration.dashboard"))

    # Block re-enrollment if already passed with B or higher
    if enroll_repo.has_passed_with_b_or_higher(student_id, section.course_id):
        flash("You already passed this course with a grade of B or higher and cannot retake it.", "danger")
        return redirect(url_for("registration.dashboard"))

    # 2. Check seat availability (FR16)
    if section.enrolled_count >= section.capacity:
        flash("No seats available in this section.", "danger")
        return redirect(url_for("registration.dashboard"))

    # 3. Check prerequisites (FR14)
    passed_ids = {t["course_id"] for t in transcript}
    required_prereqs = enroll_repo.get_prerequisites(section.course_id)
    if not all(pid in passed_ids for pid in required_prereqs):
        flash("Prerequisite not met for this course.", "danger")
        return redirect(url_for("registration.dashboard"))

    # 4. Check schedule conflict (FR15)
    for item in timetable:
        if item["day_of_week"] == section.day_of_week:
            if not (section.end_time <= item["start_time"] or section.start_time >= item["end_time"]):
                flash(
                    f"Time conflict with {item['course_name']} ({item['start_time']}-{item['end_time']}). Consult your advisor.",
                    "danger",
                )
                return redirect(url_for("registration.dashboard"))

    # 5. Check credit hour limit (FR13 & FR19)
    gpa = AcademicCalculator.calculate_gpa(transcript)
    limit = AcademicCalculator.max_credit_limit(gpa)
    current_credits = sum(t["credit_hours"] for t in timetable)
    if current_credits + section.credit_hours > limit:
        flash(f"Exceeds your credit hour limit ({limit} credits).", "danger")
        return redirect(url_for("registration.dashboard"))

    enroll_repo.enroll(student_id, section_id)
    flash(f"Successfully registered for {section.course_name}.", "success")
    return redirect(url_for("registration.dashboard"))


@registration_bp.route("/drop/<int:enrollment_id>", methods=["POST"])
def drop_section(enrollment_id):
    if session.get("role") != "student":
        return redirect(url_for("auth.login"))
    RepositoryFactory.get_repository("enrollment").drop(session["user_id"], enrollment_id)
    flash("Course dropped from your timetable.", "info")
    return redirect(url_for("registration.dashboard"))
