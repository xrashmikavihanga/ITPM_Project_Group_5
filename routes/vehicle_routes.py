from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from admin_forms import VehicleForm
from extensions import db
from models import Vehicle, Appointment
from routes.customer_routes import customer_required
bp = Blueprint("vehicles", __name__, url_prefix="/vehicles")

def owned(item_id):
    return Vehicle.query.filter_by(id=item_id, user_id=current_user.id, is_active=True).first_or_404()

@bp.get("/")
@customer_required
def index():
    return render_template("customer/vehicles.html",
                           cars=Vehicle.query.filter_by(user_id=current_user.id, is_active=True).all())

@bp.route("/new", methods=["GET", "POST"], defaults={"item_id": None})
@bp.route("/<int:item_id>", methods=["GET", "POST"])
@customer_required
def edit(item_id):
    car = owned(item_id) if item_id else Vehicle(user_id=current_user.id)
    form = VehicleForm(obj=car)
    if form.validate_on_submit():
        form.populate_obj(car)
        car.registration_number = car.registration_number.upper()
        try:
            db.session.add(car)
            db.session.commit()
            flash("Vehicle saved.", "success")
            return redirect(url_for(".index"))
        except IntegrityError:
            db.session.rollback()
            form.registration_number.errors.append("This registration number is already on record.")
    return render_template("customer/vehicle_form.html", form=form, history=car.service_records if item_id else [])

@bp.post("/<int:item_id>/delete")
@customer_required
def delete(item_id):
    car = owned(item_id)
    if Appointment.query.filter(Appointment.vehicle_id == car.id,
                                Appointment.status.in_(["Pending", "Confirmed", "In Progress"])).first():
        flash("Cancel or finish this vehicle's bookings before removing it.", "danger")
    else:
        car.is_active = False  # history is kept
        db.session.commit()
        flash("Vehicle removed.", "success")
    return redirect(url_for(".index"))
