from flask import Blueprint, render_template, request, redirect, url_for, flash
from repositories.repository_factory import RepositoryFactory
from repositories.user_repository import validate_password_strength
from controllers.auth_controller import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

ALLOWED_ROLES = ("student", "instructor", "registrar", "admin")


@admin_bp.route("/users", methods=["GET"])
@role_required("admin")
def manage_users():
    role_filter = request.args.get("role", "").strip().lower()
    if role_filter not in ALLOWED_ROLES:
        role_filter = ""

    repo = RepositoryFactory.get_repository("user")
    users = repo.get_all_users(role_filter or None)
    return render_template("admin_users.html", users=users, role_filter=role_filter)


@admin_bp.route("/users/create", methods=["POST"])
@role_required("admin")
def create_user():
    role = request.form.get("role", "").strip().lower()
    first_name = request.form.get("first_name", "").strip()
    middle_name = request.form.get("middle_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    department = request.form.get("department", "CSAI").strip() or "CSAI"

    if role not in ALLOWED_ROLES:
        flash("Please select a valid role (Student, Instructor, Registrar, or Administrator).", "danger")
        return redirect(url_for("admin.manage_users"))

    if not first_name or not last_name or not email or "@" not in email or "." not in email.split("@")[-1]:
        flash("Please provide a valid first name, last name, and university email address.", "danger")
        return redirect(url_for("admin.manage_users"))

    is_strong, pw_err = validate_password_strength(password)
    if not is_strong:
        flash(pw_err, "danger")
        return redirect(url_for("admin.manage_users"))

    repo = RepositoryFactory.get_repository("user")
    new_id, err = repo.create_user_account(
        role=role,
        first_name=first_name,
        middle_name=middle_name,
        last_name=last_name,
        email=email,
        password=password,
        department=department,
    )
    if err:
        flash(err, "danger")
        return redirect(url_for("admin.manage_users"))

    role_label = "Administrator" if role == "admin" else role.capitalize()
    flash(f"{role_label} account '{email}' created and verified successfully (ID #{new_id}).", "success")
    return redirect(url_for("admin.manage_users"))
