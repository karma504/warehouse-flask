from flask import render_template, request
from werkzeug.exceptions import HTTPException

from .extensions import api


def register_error_handlers(app):
    """Викликати ПІСЛЯ api.init_app(app), інакше smorest перезапише обробник."""

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        if request.path.startswith("/api/"):
            # формат smorest: code, status, message / errors по полях
            return api.handle_http_exception(e)
        headers = e.get_headers()
        return render_template("error.html", error=e), e.code, headers
