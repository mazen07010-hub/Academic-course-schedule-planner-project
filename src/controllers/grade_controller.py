from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from controllers.auth_controller import role_required

grade_bp = Blueprint("grade", __name__, url_prefix="/grades")


@grade_bp.route("/")
@role_required("instructor")
def instructor_sections():
    instructor_id = session["user_id"]
    sec_repo = RepositoryFactory.get_repository("section")
    enroll_repo = RepositoryFactory.get_repository("enrollment")

    sections = sec_repo.get_by_instructor(instructor_id)
    selected_section_id = request.args.get("section_id", type=int)
    if not selected_section_id and sections:
        selected_section_id = sections[0].section_id

    enrollments = enroll_repo.get_section_enrollments(selected_section_id) if selected_section_id else []
    selected_section = next((s for s in sections if s.section_id == selected_section_id), None)

    return render_template(
        "grades.html",
        sections=sections,
        selected_section=selected_section,
        enrollments=enrollments
    )


@grade_bp.route("/submit/<int:enrollment_id>", methods=["POST"])
@role_required("instructor")
def submit_grade(enrollment_id):
    section_id = request.form.get("section_id")
    grade_mark = request.form.get("grade_mark", "").strip()

    try:
        enroll_repo = RepositoryFactory.get_repository("enrollment")
        letter, status = enroll_repo.assign_or_update_grade(enrollment_id, float(grade_mark))
        flash(f"Grade saved: {grade_mark}/100 ({letter} - {status}).", "success")
    except ValueError as e:
        flash(str(e), "danger")

    return redirect(url_for("grade.instructor_sections", section_id=section_id))
