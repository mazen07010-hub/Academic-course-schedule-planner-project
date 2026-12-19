from flask import Flask, render_template
from config import SECRET_KEY
from controllers.auth_controller import auth_bp
from controllers.course_controller import course_bp
from controllers.section_controller import section_bp
from controllers.registration_controller import registration_bp
from controllers.grade_controller import grade_bp
from controllers.transcript_controller import transcript_bp
from controllers.admin_controller import admin_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = SECRET_KEY

    app.register_blueprint(auth_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(section_bp)
    app.register_blueprint(registration_bp)
    app.register_blueprint(grade_bp)
    app.register_blueprint(transcript_bp)
    app.register_blueprint(admin_bp)

    @app.route("/help")
    def help_page():
        return render_template("help.html")

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("error.html", code=404, message="The requested page was not found."), 404

    @app.errorhandler(ConnectionError)
    def db_connection_error(e):
        return render_template("error.html", code=503, message=str(e)), 503

    @app.errorhandler(500)
    def internal_error(e):
        return render_template(
            "error.html",
            code=500,
            message="An internal error occurred. Verify MySQL is running and course_planner schema is loaded."
        ), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)
