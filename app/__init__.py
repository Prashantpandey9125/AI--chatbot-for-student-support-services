
import os
from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Gemini API key diagnostic (does not reveal the key)
    print(
        "RENDER API KEY PRESENT:",
        bool(os.environ.get("GEMINI_API_KEY")),
        flush=True
    )
    print(
        "FLASK CONFIG KEY PRESENT:",
        bool(app.config.get("GEMINI_API_KEY")),
        flush=True
    )

    os.makedirs(
        os.path.join(app.root_path, "..", "instance"),
        exist_ok=True
    )

    db.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.chat import chat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(chat_bp)

    with app.app_context():
        db.create_all()

        if not User.query.filter_by(role="admin").first():
            admin = User(
                full_name="Administrator",
                email="admin@example.com",
                role="admin"
            )
            admin.set_password("Admin@123")
            db.session.add(admin)
            db.session.commit()

    return app
