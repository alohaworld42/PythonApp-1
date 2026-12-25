"""Compatibility module. Route registration is owned by create_app()."""
from app.routes.auth import auth, login, register
from app.routes.data_integration import data_integration
