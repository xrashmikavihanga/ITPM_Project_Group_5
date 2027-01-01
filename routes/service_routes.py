from flask import Blueprint, render_template
from models import ServicePackage
from routes.customer_routes import customer_required
bp = Blueprint("services", __name__, url_prefix="/services")

@bp.get("/")
@customer_required
def index():
    return render_template("customer/service_packages.html",
                           packages=ServicePackage.query.filter_by(is_active=True).order_by(ServicePackage.name).all())

@bp.get("/<int:package_id>")
@customer_required
def details(package_id):
    package = ServicePackage.query.filter_by(id=package_id, is_active=True).first_or_404()
    return render_template("customer/service_details.html", p=package)
