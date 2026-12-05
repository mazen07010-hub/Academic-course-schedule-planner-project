from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory

course_bp = Blueprint("course", __name__, url_prefix="/admin/courses")


@course_bp.route("/", methods=["GET", "POST"])
def manage_courses():
    if session.get("role") != "admin":
        return redirect(url_for("auth.login"))

    repo = RepositoryFactory.get_repository("course")
    if request.method == "POST":
        prereq_ids = request.form.getlist("prerequisite_ids")
        repo.create(
            session["user_id"],
            request.form["course_name"],
            int(request.form["credit_hours"]),
            prerequisite_ids=prereq_ids,
        )
        flash("Course created successfully.", "success")
        return redirect(url_for("course.manage_courses"))

    courses = repo.get_all()
    return render_template("admin_courses.html", courses=courses)


@course_bp.route("/delete/<int:course_id>", methods=["POST"])
def delete_course(course_id):
    if session.get("role") != "admin":
        return redirect(url_for("auth.login"))
    repo = RepositoryFactory.get_repository("course")
    repo.delete(course_id)
    flash("Course deleted.", "info")
    return redirect(url_for("course.manage_courses"))