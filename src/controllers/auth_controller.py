from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/", methods=["GET", "POST"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        repo = RepositoryFactory.get_repository("auth")
        user = repo.authenticate(email, password, role)

        if user:
            session["user_id"] = user["id"]
            session["user_name"] = f"{user['first_name']} {user['last_name']}"
            session["role"] = role
            if role == "student":
                return redirect(url_for("registration.dashboard"))
            elif role == "admin":
                return redirect(url_for("course.manage_courses"))
            elif role == "registrar":
                return redirect(url_for("section.manage_sections"))
        flash("Invalid email, password, or role.", "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
