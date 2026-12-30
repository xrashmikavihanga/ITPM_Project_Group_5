from .base import *
class Recommendation(Base):
    __tablename__ = "recommendations"
    vehicle_id = ref("vehicles")
    package_id = ref("service_packages", nullable=True)
    priority = C(db.Enum("Low", "Medium", "High"), nullable=False)
    reason = C(db.Text, nullable=False)
    confidence = C(db.Float)
    vehicle = rel("Vehicle", "recommendations")
    package = rel("ServicePackage", "recommendations")
