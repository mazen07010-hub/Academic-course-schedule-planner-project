from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from controllers.auth_controller import login_required, role_required

course_bp = Blueprint("course", __name__, url_prefix="/courses")


@course_bp.route("/")
@login_required
def list_courses():
    """FR20: List and search courses."""
    search = request.args.get("q", "").strip()
    repo = RepositoryFactory.get_repository("course")
    courses = repo.get_all(search)
    all_courses = repo.get_all() if search else courses
    return render_template("courses.html", courses=courses, all_courses=all_courses, search=search)


@course_bp.route("/create", methods=["POST"])
@role_required("admin")
def create_course():
    course_name = request.form.get("course_name", "").strip()
    credit_hours = request.form.get("credit_hours", "3")
    prereq_ids = request.form.getlist("prerequisite_ids")

    if not course_name:
        flash("Course name is required.", "danger")
        return redirect(url_for("course.list_courses"))

    repo = RepositoryFactory.get_repository("course")
    repo.create(course_name, int(credit_hours), session.get("user_id"), prereq_ids)
    flash(f"Course '{course_name}' created successfully.", "success")
    return redirect(url_for("course.list_courses"))


@course_bp.route("/delete/<int:course_id>", methods=["POST"])
@role_required("admin")
def delete_course(course_id):
    repo = RepositoryFactory.get_repository("course")
    repo.delete(course_id)
    flash("Course deleted successfully.", "info")
    return redirect(url_for("course.list_courses"))
