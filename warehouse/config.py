class Config:
    # Для розробки. У бойовому середовищі: export FLASK_SECRET_KEY=...
    SECRET_KEY = "dev-only-change-me"
    # Відносний шлях SQLite Flask-SQLAlchemy кладе в теку instance/
    SQLALCHEMY_DATABASE_URI = "sqlite:///warehouse.db"

    # flask-smorest: перші три ключі обов'язкові
    API_TITLE = "Склад: продукти харчування"
    API_VERSION = "1.0.0"
    OPENAPI_VERSION = "3.0.3"
    OPENAPI_URL_PREFIX = "/"
    OPENAPI_JSON_PATH = "openapi.json"  # -> /openapi.json
    OPENAPI_SWAGGER_UI_PATH = "/docs"
    OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/"


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"  # база в пам'яті
