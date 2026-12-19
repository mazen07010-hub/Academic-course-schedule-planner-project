from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from controllers.auth_controller import login_required, role_required

section_bp = Blueprint("section", __name__, url_prefix="/sections")


@section_bp.route("/")
@login_required
def list_sections():
    search = request.args.get("q", "").strip()
    sec_repo = RepositoryFactory.get_repository("section")
    course_repo = RepositoryFactory.get_repository("course")
    user_repo = RepositoryFactory.get_repository("user")

    return render_template(
        "sections.html",
        sections=sec_repo.get_all(search=search),
        courses=course_repo.get_all(),
        instructors=user_repo.get_all_instructors(),
        search=search
    )


@section_bp.route("/create", methods=["POST"])
@role_required("registrar")
def create_section():
    repo = RepositoryFactory.get_repository("section")
    start_time = request.form.get("start_time", "").strip()
    end_time = request.form.get("end_time", "").strip()

    if start_time >= end_time:
        flash("End time must be after start time.", "danger")
        return redirect(url_for("section.list_sections"))

    try:
        repo.create(
            course_id=request.form["course_id"],
            instructor_id=request.form.get("instructor_id") or None,
            registrar_id=session.get("user_id"),
            semester=request.form["semester"].strip(),
            capacity=int(request.form["capacity"]),
            room=request.form["room"].strip(),
            days=request.form.get("days", "Sun/Tue").strip(),
            start_time=start_time,
            end_time=end_time,
        )

        flash("New course section added successfully.", "success")

    except ValueError as e:
        flash(str(e), "danger")

    return redirect(url_for("section.list_sections"))


@section_bp.route("/delete/<int:section_id>", methods=["POST"])
@role_required("registrar")
def delete_section(section_id):
    repo = RepositoryFactory.get_repository("section")
    repo.delete(section_id)
    flash("Section removed successfully.", "info")
    return redirect(url_for("section.list_sections"))