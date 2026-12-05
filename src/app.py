from flask import Flask
from controllers.auth_controller import auth_bp
from controllers.course_controller import course_bp
from controllers.section_controller import section_bp
from controllers.registration_controller import registration_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = "csai203_secret_key"

    app.register_blueprint(auth_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(section_bp)
    app.register_blueprint(registration_bp)
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
