from flask import Flask
from .extensions import db, login_manager, migrate, csrf
from .config_routes import register_blueprints
from .models import seed_admin_if_missing

def create_app():
    app = Flask(__name__, static_url_path="/static", static_folder="static")
    app.config.from_object("config.Config")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    register_blueprints(app)

    with app.app_context():
        db.create_all()
        seed_admin_if_missing()

    return app
