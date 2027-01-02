"""All notification reads and writes. notify() does not commit, so it joins the caller's transaction."""
from ai.recommendation_model import load_model
from ai.recommendation_service import recommend
from extensions import db
from models import Notification, Vehicle, Appointment

def notify(user_id, message, appointment_id=None, vehicle_id=None, key=None):
    if key and Notification.query.filter_by(event_key=key).first():
        return False
    db.session.add(Notification(user_id=user_id, message=message[:255], appointment_id=appointment_id,
                                vehicle_id=vehicle_id, event_key=key))
    return True

def for_user(user_id):
    return Notification.query.filter_by(user_id=user_id).order_by(Notification.created_at.desc(), Notification.id.desc())

def mark_read(user_id, notification_id=None):
    query = Notification.query.filter_by(user_id=user_id, is_read=False)
    if notification_id:
        Notification.query.filter_by(id=notification_id, user_id=user_id).first_or_404()
        query = query.filter_by(id=notification_id)
    query.update({"is_read": True})
    db.session.commit()

def send_reminders():
    """One reminder per vehicle, service and service cycle, for services at or past their interval."""
    model, sent = load_model(), 0
    for car in Vehicle.query.filter_by(is_active=True).all():
        results, history, _ = recommend(car, model)
        for r in (r for r in results if r["ratio"] >= 1):
            package = r["package"]
            if Appointment.query.filter(Appointment.vehicle_id == car.id, Appointment.package_id == package.id,
                                        Appointment.status.in_(["Pending", "Confirmed", "In Progress"])).first():
                continue
            last = next((h.id for h in history if h.package_id == package.id), 0)
            sent += notify(car.user_id, f"Maintenance reminder: {package.name} may be due for {car.registration_number}.",
                           vehicle_id=car.id, key=f"reminder:{car.id}:{package.id}:{last}")
    db.session.commit()
    return sent
