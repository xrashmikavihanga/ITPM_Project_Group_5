from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user
from sqlalchemy.exc import IntegrityError, OperationalError
from extensions import db
from models import Vehicle, ServicePackage, ServiceCenter, TimeSlot, Appointment, ServiceUpdate
from services.notification_service import notify
from routes.customer_routes import customer_required
bp = Blueprint("booking", __name__)
MAX_DAYS, CANCEL_HOURS = 60, 24  # configurable booking rules; times are server local time
STAGES = list(ServiceUpdate.stage.type.enums)
ACTIVE = ("Pending", "Confirmed", "In Progress")

def starts(slot):
    return datetime.combine(slot.slot_date, slot.start_time)
def minutes(slot):
    return (datetime.combine(slot.slot_date, slot.end_time) - starts(slot)).seconds // 60
def bookable(slot, package):
    return (slot.is_enabled and starts(slot) > datetime.now() and minutes(slot) >= package.duration_minutes
            and slot.slot_date <= date.today() + timedelta(days=MAX_DAYS))
def can_cancel(a):
    return a.status in ("Pending", "Confirmed") and starts(a.slot) - datetime.now() >= timedelta(hours=CANCEL_HOURS)
def owned(appointment_id):
    return Appointment.query.filter_by(id=appointment_id, user_id=current_user.id).first_or_404()

@bp.get("/api/slots")
@customer_required
def slots():
    package = db.session.get(ServicePackage, request.args.get("package", 0, type=int))
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        return jsonify(error="Choose a valid date."), 400
    if not package or not package.is_active or not date.today() <= day <= date.today() + timedelta(days=MAX_DAYS):
        return jsonify(error=f"Choose a service and a date within {MAX_DAYS} days."), 400
    taken = db.session.query(Appointment.active_slot_id).filter(Appointment.active_slot_id.isnot(None))
    found = TimeSlot.query.filter(TimeSlot.center_id == request.args.get("center", 0, type=int),
                                  TimeSlot.slot_date == day, ~TimeSlot.id.in_(taken)).order_by(TimeSlot.start_time)
    return jsonify(slots=[{"id": s.id, "label": f"{s.start_time:%H:%M} to {s.end_time:%H:%M}"}
                          for s in found if bookable(s, package)])

def create_booking(user_id, vehicle_id, package_id, center_id, slot_id, day):
    """One transaction. Returns (appointment, None) or (None, message)."""
    db.session.commit()  # start fresh so reads made after the locks are current
    try:
        vehicle = Vehicle.query.filter_by(id=vehicle_id, user_id=user_id, is_active=True).with_for_update().first()
        slot = TimeSlot.query.filter_by(id=slot_id, center_id=center_id).with_for_update().first()
        package = ServicePackage.query.filter_by(id=package_id, is_active=True).first()
        error = None
        if not (vehicle and slot and package):
            error = "Choose your vehicle, a service, a center and a time."
        elif str(slot.slot_date) != day or not bookable(slot, package):
            error = "That time is not available for this service."
        elif Appointment.query.filter_by(active_slot_id=slot.id).first():
            error = "That time has just been booked. Choose another."
        elif (Appointment.query.join(TimeSlot, Appointment.slot_id == TimeSlot.id)
              .filter(Appointment.vehicle_id == vehicle.id, Appointment.status.in_(ACTIVE),
                      TimeSlot.slot_date == slot.slot_date, TimeSlot.start_time < slot.end_time,
                      TimeSlot.end_time > slot.start_time).first()):
            error = "This vehicle already has a booking at that time."
        if error:
            db.session.rollback()
            return None, error
        appointment = Appointment(user_id=user_id, vehicle=vehicle, package=package, slot=slot,
                                  active_slot_id=slot.id, total_price=package.price, status="Pending")
        db.session.add_all([appointment, ServiceUpdate(appointment=appointment, stage=STAGES[0])])
        db.session.commit()
        return appointment, None
    except (IntegrityError, OperationalError):  # unique slot clash or lock failure
        db.session.rollback()
        return None, "That time could not be booked. Choose another or try again."

@bp.route("/book", methods=["GET", "POST"])
@customer_required
def book():
    if request.method == "POST":
        ids = [request.form.get(k, 0, type=int) for k in ("vehicle", "package", "center", "slot")]
        appointment, error = create_booking(current_user.id, *ids, request.form.get("date", ""))
        if appointment:
            return redirect(url_for(".confirmation", appointment_id=appointment.id))
        flash(error, "danger")
    return render_template("customer/book_service.html",
        vehicles=Vehicle.query.filter_by(user_id=current_user.id, is_active=True).all(),
        packages=ServicePackage.query.filter_by(is_active=True).all(), centers=ServiceCenter.query.all(),
        selected=request.values.get("package", type=int), today=date.today(), last=date.today() + timedelta(days=MAX_DAYS))

@bp.get("/appointments/<int:appointment_id>/confirmation")
@customer_required
def confirmation(appointment_id):
    return render_template("customer/booking_confirmation.html", a=owned(appointment_id))

@bp.get("/appointments")
@customer_required
def mine():
    groups = {"Upcoming": [], "Previous": [], "Cancelled": []}
    for a in Appointment.query.filter_by(user_id=current_user.id).order_by(Appointment.created_at.desc()):
        key = ("Cancelled" if a.status == "Cancelled" else
               "Upcoming" if a.status in ACTIVE and a.slot.slot_date >= date.today() else "Previous")
        groups[key].append(a)
    return render_template("customer/my_appointments.html", groups=groups, can_cancel=can_cancel)

@bp.get("/appointments/<int:appointment_id>")
@customer_required
def tracking(appointment_id):
    a = owned(appointment_id)
    return render_template("customer/appointment_tracking.html", a=a, stages=STAGES,
                           recorded={u.stage: u.created_at for u in a.updates})

@bp.post("/appointments/<int:appointment_id>/cancel")
@customer_required
def cancel(appointment_id):
    user_id = current_user.id
    db.session.commit()
    a = Appointment.query.filter_by(id=appointment_id, user_id=user_id).with_for_update().first_or_404()
    if can_cancel(a):
        a.status, a.active_slot_id = "Cancelled", None
        notify(user_id, f"Booking #{a.id} was cancelled.", appointment_id=a.id)
        db.session.commit()
        flash("Booking cancelled.", "success")
    else:
        db.session.rollback()
        flash(f"Only pending or confirmed bookings at least {CANCEL_HOURS} hours away can be cancelled.", "danger")
    return redirect(url_for(".mine"))
