from datetime import date
from functools import wraps
from flask import Blueprint, render_template, abort, redirect, url_for, flash
from flask_login import login_required, login_user, current_user
from sqlalchemy.exc import IntegrityError
from extensions import db
from forms import ProfileForm
from models import Vehicle, Appointment, TimeSlot, Recommendation
bp = Blueprint("customer", __name__)

def customer_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "customer":
            abort(403)
        return view(*args, **kwargs)
    return wrapped

@bp.get("/")
@customer_required
def dashboard():
    mine = Appointment.query.filter_by(user_id=current_user.id)
    vehicles = Vehicle.query.filter_by(user_id=current_user.id, is_active=True).all()
    upcoming = (mine.join(TimeSlot, Appointment.slot_id == TimeSlot.id)
                .filter(Appointment.status.in_(["Pending", "Confirmed", "In Progress"]), TimeSlot.slot_date >= date.today())
                .order_by(TimeSlot.slot_date, TimeSlot.start_time).all())
    stats = [("Vehicles", "car-front", len(vehicles)), ("Upcoming", "calendar-event", len(upcoming)),
             ("Completed", "check-circle", mine.filter_by(status="Completed").count()),
             ("Pending", "hourglass-split", mine.filter_by(status="Pending").count())]
    recommendations = (Recommendation.query.join(Vehicle).filter(Vehicle.user_id == current_user.id)
                       .order_by(Recommendation.created_at.desc()).limit(3).all())
    return render_template("customer/dashboard.html", stats=stats, vehicles=vehicles, upcoming=upcoming[:5],
                           recent=mine.order_by(Appointment.created_at.desc()).limit(5).all(),
                           recommendations=recommendations)

@bp.route("/profile", methods=["GET", "POST"])
@customer_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        email = form.email.data.lower()
        sensitive = email != current_user.email or form.new_password.data
        if sensitive and not current_user.check_password(form.current_password.data or ""):
            form.current_password.errors.append("Enter your current password.")
        else:
            user = current_user._get_current_object()
            user.full_name, user.email = form.full_name.data, email
            user.phone, user.address = form.phone.data, form.address.data
            if form.new_password.data:
                user.set_password(form.new_password.data)
            try:
                db.session.commit()
                login_user(user)
                flash("Profile saved.", "success")
                return redirect(url_for("customer.profile"))
            except IntegrityError:
                db.session.rollback()
                form.email.errors.append("This email is already registered.")
    return render_template("customer/profile.html", form=form)
