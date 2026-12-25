"""Isolated legacy BuyRoll demo, independent from the current Shopfollow app."""
import os
import secrets
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app(config=None):
    app = Flask(__name__)
    # Never inherit DATABASE_URL or load .env. This historical prototype has
    # a different schema and must not attach to any current production store.
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('LEGACY_DEMO_SECRET_KEY') or secrets.token_urlsafe(32),
        SQLALCHEMY_DATABASE_URI='sqlite:///legacy-demo.sqlite3',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        MAX_CONTENT_LENGTH=64 * 1024,
        ENABLE_PROVIDER_IMPORTS=False, PRODUCT_IMPORTERS={},
    )
    if config:
        app.config.update(config)
    if not app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite:///'):
        raise RuntimeError('Legacy demo supports only an isolated SQLite database')
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    csrf.init_app(app)
    from app.routes.auth import auth
    from app.routes.data_integration import data_integration
    from app.main_routes import main
    app.register_blueprint(auth)
    app.register_blueprint(data_integration)
    app.register_blueprint(main)

    @app.cli.command('init-demo-db')
    def init_demo_db():
        """Create a fresh local legacy-demo database; not a migration."""
        db.create_all()
        print('Local demo schema ready')

    return app

from app import models
