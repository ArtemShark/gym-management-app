from .auth.routes import auth_bp
from .main.routes import main_bp
from .admin.routes import admin_bp

def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
