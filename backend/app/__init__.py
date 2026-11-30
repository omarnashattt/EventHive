"""EventHive Flask application factory."""
from flask import Flask
from flask_cors import CORS
from sqlalchemy import text
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import db, jwt
from .utils.errors import ApiError
from .utils.responses import error, success


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.sort_keys = False

    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from . import models  # noqa: F401  (register models with SQLAlchemy)
    from .routes import register_blueprints

    register_blueprints(app)
    _register_error_handlers(app)
    _register_jwt_handlers()

    @app.get("/api/health")
    def health():
        """Liveness check that also confirms the database is reachable."""
        try:
            db.session.execute(text("SELECT 1"))
            database = "ok"
        except Exception:  # noqa: BLE001
            database = "unreachable"
        status = 200 if database == "ok" else 503
        return success({"database": database}, "EventHive API is running", status)

    return app


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(exc: ApiError):
        return error(exc.message, exc.status, exc.errors)

    @app.errorhandler(HTTPException)
    def handle_http(exc: HTTPException):
        return error(exc.description or exc.name, exc.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        app.logger.exception("Unhandled error: %s", exc)
        db.session.rollback()
        return error("Internal server error", 500)


def _register_jwt_handlers() -> None:
    @jwt.unauthorized_loader
    def missing_token(reason):
        return error("Authentication required", 401)

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return error("Invalid token", 401)

    @jwt.expired_token_loader
    def expired_token(header, payload):
        return error("Token has expired, please log in again", 401)

    @jwt.token_in_blocklist_loader
    def token_revoked(header, payload):
        from .services.auth_service import is_token_revoked

        return is_token_revoked(payload["jti"])

    @jwt.revoked_token_loader
    def revoked_token(header, payload):
        return error("Token has been revoked, please log in again", 401)
