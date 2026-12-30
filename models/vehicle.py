from .base import *
class Vehicle(Base):
    __tablename__ = "vehicles"
    user_id = ref("users")
    brand, model = C(S(60), nullable=False), C(S(60), nullable=False)
    year, mileage = C(I, nullable=False), C(I, nullable=False)
    registration_number = C(S(20), unique=True, nullable=False)
    fuel_type, transmission = C(S(20), nullable=False), C(S(20), nullable=False)
    category = C(S(30), nullable=False)
    driving_pattern = C(db.Enum("City", "Highway", "Mixed"), nullable=False)
    is_active = C(db.Boolean, default=True, nullable=False)
    owner = rel("User", "vehicles")
class ServiceRecord(Base):
    __tablename__ = "service_records"
    vehicle_id, package_id, center_id = ref("vehicles"), ref("service_packages"), ref("service_centers")
    service_date = C(db.Date, nullable=False)
    mileage = C(I, nullable=False)
    cost = C(db.Numeric(10, 2), nullable=False)
    notes = C(db.Text)
    vehicle = rel("Vehicle", "service_records")
    package = rel("ServicePackage", "service_records")
    center = rel("ServiceCenter", "service_records")
