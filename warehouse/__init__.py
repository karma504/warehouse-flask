from flask import Flask

from .config import Config
from .extensions import api, db, migrate


def create_app(config_class=Config, database_uri=None):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config.from_prefixed_env()  # FLASK_SECRET_KEY, FLASK_SQLALCHEMY_DATABASE_URI
    if database_uri is not None:
        # Явний аргумент сильніший за оточення: тести не потраплять у справжню базу
        app.config["SQLALCHEMY_DATABASE_URI"] = database_uri

    app.json.ensure_ascii = False  # кирилиця літерами в JSON

    db.init_app(app)
    migrate.init_app(app, db)
    api.init_app(app)

    # Без цього імпорту Alembic не побачить модель ("No changes in schema detected")
    from . import models  # noqa: F401
    from .cli import register_cli
    from .errors import register_error_handlers
    from .products import blp as products_blp
    from .views import bp as main_bp

    app.register_blueprint(main_bp)
    api.register_blueprint(products_blp)  # не app.register_blueprint: інакше порожня специфікація
    register_error_handlers(app)  # після api.init_app
    register_cli(app)
    return app
