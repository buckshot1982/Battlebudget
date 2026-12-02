"""Application factory for BattleBudget."""
from flask import Flask

from config import Config
from .extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    # Blueprints = one per feature area (matches the component diagram)
    from .auth.routes import bp as auth_bp
    from .main.routes import bp as main_bp
    from .bills.routes import bp as bills_bp
    from .debts.routes import bp as debts_bp
    from .goals.routes import bp as goals_bp
    from .register.routes import bp as register_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(bills_bp, url_prefix="/bills")
    app.register_blueprint(debts_bp, url_prefix="/debts")
    app.register_blueprint(goals_bp, url_prefix="/goals")
    app.register_blueprint(register_bp, url_prefix="/transactions")

    with app.app_context():
        from . import models  # noqa: F401  (registers tables)
        db.create_all()

    return app
