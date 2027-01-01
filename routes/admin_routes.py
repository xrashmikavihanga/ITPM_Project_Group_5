from datetime import date
import plotly.graph_objects as go
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from sqlalchemy import func, extract, or_
from sqlalchemy.exc import IntegrityError
from admin_forms import CustomerForm, VehicleForm, PackageForm, SlotForm
from extensions import db, login_manager
from models import (User, Vehicle, ServiceRecord, ServicePackage, ServiceCenter, ServiceRule, TimeSlot,
                    Appointment, ServiceUpdate, Recommendation)
from services.notification_service import notify, send_reminders
bp = Blueprint("admin", __name__, url_prefix="/admin")
STAGES = list(ServiceUpdate.stage.type.enums)
STATUS_FOR = dict(zip(STAGES[1:], ["Confirmed", "Confirmed", "In Progress", "In Progress", "Completed"]))
NOTICES = {"Booking Confirmed": "is confirmed", "Service In Progress": "has started", "Service Completed": "is completed"}

@bp.before_request
def admins_only():
    if not current_user.is_authenticated:
        return login_manager.unauthorized()
    if current_user.role != "admin":
        abort(403)

def page(query, *columns):
    term = request.args.get("q", "").strip()
    if term and columns:
        query = query.filter(or_(*[c.icontains(term, autoescape=True) for c in columns]))
    return query.paginate(per_page=15, error_out=False)

def save(message):
    try:
        db.session.commit()
        flash(message, "success")
        return True
    except IntegrityError:
        db.session.rollback()
        flash("Not saved: that value already exists.", "danger")
        return False

def chart(trace, title, first=False):
    figure = go.Figure(trace)
    figure.update_layout(title=title, height=320, margin=dict(l=40, r=20, t=50, b=40))
    return figure.to_html(full_html=False, include_plotlyjs="cdn" if first else False, config={"responsive": True})

def monthly(column, value, query):
    year, month = extract("year", column), extract("month", column)
    rows = query.with_entities(year, month, value).group_by(year, month).order_by(year.desc(), month.desc()).limit(12).all()
    return [f"{int(y)}-{int(m):02d}" for y, m, _ in rows[::-1]], [float(v) for *_, v in rows[::-1]]

@bp.get("/")
def dashboard():
    count = lambda status: Appointment.query.filter_by(status=status).count()
    done = Appointment.query.filter(Appointment.status == "Completed")
    revenue = done.with_entities(func.coalesce(func.sum(Appointment.total_price), 0)).scalar()
    stats = [("Customers", "people", User.query.filter_by(role="customer").count()),
             ("Vehicles", "car-front", Vehicle.query.count()), ("Appointments", "calendar", Appointment.query.count()),
             ("Pending", "hourglass-split", count("Pending")), ("Confirmed", "calendar-check", count("Confirmed")),
             ("Completed", "check-circle", count("Completed")), ("Revenue (LKR)", "cash", f"{revenue:,.0f}")]
    months, bookings = monthly(Appointment.created_at, func.count(Appointment.id), Appointment.query)
    paid_months, paid = monthly(TimeSlot.slot_date, func.sum(Appointment.total_price), done.join(TimeSlot))
    statuses = db.session.query(Appointment.status, func.count()).group_by(Appointment.status).all()
    popular = (db.session.query(ServicePackage.name, func.count()).join(Appointment)
               .filter(Appointment.status != "Cancelled").group_by(ServicePackage.name)
               .order_by(func.count().desc()).limit(8).all())
    charts = [chart(go.Bar(x=months, y=bookings), "Monthly bookings", True),
              chart(go.Bar(x=paid_months, y=paid), "Monthly revenue, completed services (LKR)"),
              chart(go.Pie(labels=[s for s, _ in statuses], values=[n for _, n in statuses]), "Appointment status"),
              chart(go.Bar(x=[s for s, _ in popular], y=[n for _, n in popular]), "Most booked services")]
    return render_template("admin/admin_dashboard.html", stats=stats, charts=charts)

@bp.get("/appointments")
def appointments():
    query = Appointment.query.join(Appointment.user).join(Appointment.vehicle).order_by(Appointment.id.desc())
    if request.args.get("status"):
        query = query.filter(Appointment.status == request.args["status"])
    upcoming = {}
    rows = page(query, User.full_name, User.email, Vehicle.registration_number)
    for a in rows.items:
        done = {u.stage for u in a.updates}
        furthest = max((STAGES.index(s) for s in done), default=0)
        if a.status not in ("Cancelled", "Completed") and furthest + 1 < len(STAGES):
            upcoming[a.id] = STAGES[furthest + 1]
    return render_template("admin/manage_appointments.html", rows=rows, upcoming=upcoming,
                           statuses=Appointment.status.type.enums)

@bp.post("/appointments/<int:item_id>")
def update_appointment(item_id):
    db.session.commit()
    a = Appointment.query.filter_by(id=item_id).with_for_update().first_or_404()
    action = request.form.get("action")
    done = [STAGES.index(u.stage) for u in a.updates]
    step = max(done, default=0) + 1
    if action == "ready" and a.status == "Completed":
        notify(a.user_id, f"Your vehicle {a.vehicle.registration_number} is ready for collection.",
               appointment_id=a.id, key=f"ready:{a.id}")
        save("Customer told the vehicle is ready.")
        return redirect(url_for(".appointments"))
    if action == "cancel" and a.status in ("Pending", "Confirmed"):
        a.status, a.active_slot_id = "Cancelled", None
        message = "was cancelled"
    elif a.status not in ("Cancelled", "Completed") and step < len(STAGES) and action == STAGES[step]:
        if action == STAGES[-1]:
            mileage = request.form.get("mileage", type=int)
            if mileage is None or not a.vehicle.mileage <= mileage <= 3000000:
                db.session.rollback()
                flash(f"Enter the mileage at service, at least {a.vehicle.mileage}.", "danger")
                return redirect(url_for(".appointments"))
            a.vehicle.mileage = mileage
            db.session.add(ServiceRecord(vehicle=a.vehicle, package=a.package, center=a.slot.center, mileage=mileage,
                                         service_date=date.today(), cost=a.total_price,
                                         notes=request.form.get("notes", "").strip()[:1000]))
        db.session.add(ServiceUpdate(appointment=a, stage=action))
        a.status, message = STATUS_FOR[action], NOTICES.get(action)
    else:
        db.session.rollback()
        flash("That change is not allowed for this booking now.", "danger")
        return redirect(url_for(".appointments"))
    if message:
        notify(a.user_id, f"Booking #{a.id} {message}.", appointment_id=a.id)
    save(f"Booking #{a.id} updated.")
    return redirect(url_for(".appointments"))

@bp.get("/customers")
def customers():
    query = User.query.filter_by(role="customer").order_by(User.full_name)
    return render_template("admin/manage_customers.html", rows=page(query, User.full_name, User.email, User.phone))

@bp.get("/vehicles")
def vehicles():
    query = Vehicle.query.order_by(Vehicle.id.desc())
    return render_template("admin/manage_vehicles.html",
                           rows=page(query, Vehicle.registration_number, Vehicle.brand, Vehicle.model))

def edit(item, form_class, title, back, **context):
    form = form_class(obj=item)
    if form.validate_on_submit():
        form.populate_obj(item)
        db.session.add(item)
        if save("Saved."):
            return redirect(url_for(back))
    return render_template("admin/edit.html", form=form, title=title, item=item, **context)

@bp.route("/customers/<int:item_id>", methods=["GET", "POST"])
def customer(item_id):
    user = User.query.filter_by(id=item_id, role="customer").first_or_404()
    return edit(user, CustomerForm, f"{user.full_name} ({user.email})", ".customers",
                vehicles=user.vehicles, bookings=user.appointments)

@bp.route("/vehicles/<int:item_id>", methods=["GET", "POST"])
def vehicle(item_id):
    car = db.get_or_404(Vehicle, item_id)
    return edit(car, VehicleForm, f"Vehicle {car.registration_number}, owner {car.owner.full_name}", ".vehicles",
                history=car.service_records)

@bp.route("/services/new", methods=["GET", "POST"], defaults={"item_id": None})
@bp.route("/services/<int:item_id>", methods=["GET", "POST"])
def service(item_id):
    item = db.get_or_404(ServicePackage, item_id) if item_id else ServicePackage()
    return edit(item, PackageForm, "Service package", ".services")

@bp.get("/services")
def services():
    rows = page(ServicePackage.query.order_by(ServicePackage.name), ServicePackage.name)
    return render_template("admin/manage_services.html", rows=rows)

@bp.post("/services/<int:item_id>/toggle")
def toggle_service(item_id):
    item = db.get_or_404(ServicePackage, item_id)
    item.is_active = not item.is_active
    save("Service updated.")
    return redirect(url_for(".services"))

@bp.route("/slots", methods=["GET", "POST"])
def slots():
    form = SlotForm()
    form.center_id.choices = [(c.id, c.name) for c in ServiceCenter.query.all()]
    if form.validate_on_submit():
        center = ServiceCenter.query.filter_by(id=form.center_id.data).with_for_update().first()
        clash = TimeSlot.query.filter(TimeSlot.center_id == center.id, TimeSlot.slot_date == form.slot_date.data,
                                      TimeSlot.start_time < form.end_time.data,
                                      TimeSlot.end_time > form.start_time.data).first()
        if form.slot_date.data < date.today() or form.end_time.data <= form.start_time.data or clash:
            flash("Use a future date, a closing time after opening, and no overlap with another slot.", "danger")
        else:
            slot = TimeSlot()
            form.populate_obj(slot)
            db.session.add(slot)
            if save("Slot added."):
                return redirect(url_for(".slots"))
    rows = page(TimeSlot.query.filter(TimeSlot.slot_date >= date.today())
                .order_by(TimeSlot.slot_date, TimeSlot.start_time))
    booked = {a.active_slot_id: a for a in Appointment.query.filter(
        Appointment.active_slot_id.in_([s.id for s in rows.items]))}
    return render_template("admin/manage_time_slots.html", rows=rows, form=form, booked=booked)

@bp.post("/slots/<int:item_id>/toggle")
def toggle_slot(item_id):
    slot = db.get_or_404(TimeSlot, item_id)
    slot.is_enabled = not slot.is_enabled
    save("Slot updated. Existing bookings are unchanged.")
    return redirect(url_for(".slots"))

@bp.post("/reminders")
def reminders():
    flash(f"{send_reminders()} new maintenance reminders sent.", "success")
    return redirect(url_for(".ai"))

@bp.route("/ai", methods=["GET", "POST"])
def ai():
    if request.method == "POST":
        package = db.get_or_404(ServicePackage, request.form.get("package", 0, type=int))
        km, months = request.form.get("km", type=int), request.form.get("months", type=int)
        if km and months and 0 < km <= 500000 and 0 < months <= 240:
            package.rule = package.rule or ServiceRule()
            package.rule.interval_km, package.rule.interval_months = km, months
            save("Interval saved.")
        else:
            flash("Enter 1 to 500,000 km and 1 to 240 months.", "danger")
        return redirect(url_for(".ai"))
    frequent = (db.session.query(ServicePackage.name, func.count()).join(Recommendation)
                .group_by(ServicePackage.name).order_by(func.count().desc()).all())
    return render_template("admin/ai_management.html", frequent=frequent,
                           packages=ServicePackage.query.order_by(ServicePackage.name).all(),
                           rows=page(Recommendation.query.order_by(Recommendation.id.desc())))
