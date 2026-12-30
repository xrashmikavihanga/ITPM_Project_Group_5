from .base import *
class Notification(Base):
    __tablename__ = "notifications"
    user_id = ref("users")
    appointment_id = ref("appointments", nullable=True)
    vehicle_id = ref("vehicles", nullable=True)
    event_key = C(S(120), unique=True)  # stops one-off notices being repeated
    message = C(S(255), nullable=False)
    is_read = C(db.Boolean, default=False, nullable=False)
    user = rel("User", "notifications")
