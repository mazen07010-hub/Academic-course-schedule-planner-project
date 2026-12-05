from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory

section_bp = Blueprint("section", __name__, url_prefix="/registrar/sections")


@section_bp.route("/", methods=["GET", "POST"])
def manage_sections():
    if session.get("role") != "registrar":
        return redirect(url_for("auth.login"))

    section_repo = RepositoryFactory.get_repository("section")
    course_repo = RepositoryFactory.get_repository("course")

    if request.method == "POST":
        section_repo.create(
            int(request.form["course_id"]),
            session["user_id"],
            request.form["semester"],
            int(request.form["capacity"]),
            request.form["room"],
            request.form["day_of_week"],
            request.form["start_time"],
            request.form["end_time"],
        )
        flash("Section added successfully.", "success")
        return redirect(url_for("section.manage_sections"))

    return render_template(
        "registrar_sections.html",
        sections=section_repo.get_all(),
        courses=course_repo.get_all(),
    )


@section_bp.route("/delete/<int:section_id>", methods=["POST"])
def delete_section(section_id):
    if session.get("role") != "registrar":
        return redirect(url_for("auth.login"))
    RepositoryFactory.get_repository("section").delete(section_id)
    flash("Section removed.", "info")
    return redirect(url_for("section.manage_sections"))
