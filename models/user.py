from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager
from .base import *
class User(UserMixin, Base):
    __tablename__ = "users"
    full_name = C(S(120), nullable=False)
    email = C(S(190), unique=True, nullable=False)
    phone = C(S(20), nullable=False)
    address = C(S(255), nullable=False)
    password_hash = C(S(255), nullable=False)
    role = C(db.Enum("customer", "admin"), default="customer", nullable=False)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)
    def get_id(self):
        # A password change alters this value and ends other sessions.
        return f"{self.id}:{self.password_hash[-16:]}"
@login_manager.user_loader
def load_user(value):
    uid, _, _ = value.partition(":")
    user = db.session.get(User, int(uid)) if uid.isdigit() else None
    return user if user and user.get_id() == value else None
