from flask import Flask, render_template
from config import Config
from extensions import db, login_manager, csrf
import models

def create_app(overrides=None):

    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})

    if not app.config["SECRET_KEY"] or not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("Set SECRET_KEY and the DB_ settings in .env")

    for ext in (db, login_manager, csrf):
        ext.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.session_protection = "strong"
    from routes.auth_routes import bp as auth
    from routes.customer_routes import bp as customer
    from routes.recommendation_routes import bp as recommendations
    app.register_blueprint(recommendations)
    from routes.service_routes import bp as services
    from routes.booking_routes import bp as booking
    app.register_blueprint(services)
    app.register_blueprint(booking)
    from routes.admin_routes import bp as admin
    app.register_blueprint(admin)
    from routes.notification_routes import bp as notifications
    from routes.vehicle_routes import bp as vehicles
    app.register_blueprint(notifications)
    app.register_blueprint(vehicles)
    app.register_blueprint(auth)
    app.register_blueprint(customer)

    for code, text in ((400, "The request expired or was invalid. Go back, refresh and try again."), (403, "You don't have access to this page."), (404, "Page not found."), (500, "Something went wrong.")):
        def handler(e, code=code, text=text):
            if code == 500:
                db.session.rollback()
            return render_template("errors/error.html", code=code, text=text), code
        app.register_error_handler(code, handler)
    return app

if __name__ == "__main__":
    create_app().run()
