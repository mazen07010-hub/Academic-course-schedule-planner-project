from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from repositories.repository_factory import RepositoryFactory
from repositories.user_repository import validate_password_strength
from functools import wraps


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapped


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("auth.login"))
            if session.get("role") not in allowed_roles:
                flash("Access denied: you do not have permission to perform this action.", "danger")
                return redirect(url_for("auth.dashboard"))
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    role = session.get("role")
    if role == "admin":
        return redirect(url_for("course.list_courses"))
    elif role == "registrar":
        return redirect(url_for("section.list_sections"))
    elif role == "instructor":
        return redirect(url_for("grade.instructor_sections"))
    return redirect(url_for("registration.timetable"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")

        repo = RepositoryFactory.get_repository("user")
        user, err = repo.authenticate(email, password, role)
        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["first_name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['first_name']}!", "success")
            return redirect(url_for("auth.dashboard"))
        flash(err or "Invalid credentials.", "danger")
    return render_template("login.html")


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    repo = RepositoryFactory.get_repository("user")
    user_id = session["user_id"]
    role = session["role"]

    if request.method == "POST":
        action = request.form.get("action")
        if action == "change_password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            is_strong, pw_err = validate_password_strength(new_pw)
            if not is_strong:
                flash(pw_err, "danger")
            else:
                ok, msg = repo.change_password(user_id, role, current_pw, new_pw)
                flash(msg, "success" if ok else "danger")
        else:
            flash("Changing profile names is not permitted.", "danger")
        return redirect(url_for("auth.profile"))

    user = repo.get_user_profile(user_id, role)
    return render_template("profile.html", user=user)


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
