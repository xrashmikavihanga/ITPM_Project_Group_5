from .base import *
class ServicePackage(Base):
    __tablename__ = "service_packages"
    name = C(S(100), unique=True, nullable=False)
    description, included = C(db.Text, nullable=False), C(db.Text)
    price = C(db.Numeric(10, 2), nullable=False)
    duration_minutes = C(I, nullable=False)
    is_active = C(db.Boolean, default=True, nullable=False)
class ServiceCenter(Base):
    __tablename__ = "service_centers"
    name = C(S(120), unique=True, nullable=False)
    address, phone = C(S(255), nullable=False), C(S(20), nullable=False)
class ServiceRule(Base):
    __tablename__ = "service_rules"
    package_id = ref("service_packages", unique=True)
    interval_km, interval_months = C(I, nullable=False), C(I, nullable=False)
    package = db.relationship("ServicePackage", backref=db.backref("rule", uselist=False, passive_deletes="all"))
