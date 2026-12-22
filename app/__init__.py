
import os
from datetime import datetime, timedelta

from flask import Flask
from dotenv import load_dotenv

from .extensions import db, migrate, csrf, login_manager
from .models import User
from .routes import bp
from .commands import register_commands


def create_app(test_config=None):
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv(
            "DATABASE_URL",
            "sqlite:///real_estate.db"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        WTF_CSRF_TIME_LIMIT=None,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv(
            "COOKIE_SECURE", "false"
        ).lower() == "true",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        FERNET_KEY=os.getenv("FERNET_KEY", ""),
        DEBUG=os.getenv("FLASK_ENV") == "development",
    )

    if test_config:
        app.config.update(test_config)

    # Инициализация расширений
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)

    # Настройки авторизации
    login_manager.login_view = "main.login"
    login_manager.login_message = "Для продолжения войдите в систему."
    login_manager.login_message_category = "warning"

    # Подключение маршрутов и команд
    app.register_blueprint(bp)
    register_commands(app)

    # Загрузка пользователя из сессии
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Глобальные переменные для шаблонов
    @app.context_processor
    def inject_globals():
        from flask import request
        return {"current_path": request.path, "minimum_datetime": (datetime.now() + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M")}

    return app
