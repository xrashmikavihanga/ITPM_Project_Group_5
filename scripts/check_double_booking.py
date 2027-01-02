"""Race two customers for one slot. Run ONLY on a disposable database: it creates test rows."""
import sys, pathlib, uuid; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from app import create_app
from extensions import db
from models import User, Vehicle, ServicePackage, ServiceCenter, TimeSlot
from routes.booking_routes import create_booking
app = create_app()
with app.app_context():
    tag = uuid.uuid4().hex[:8]
    package = ServicePackage(name=tag, description="test", price=1, duration_minutes=30)
    center = ServiceCenter(name=tag, address="test", phone="1")
    slot = TimeSlot(center=center, slot_date=date.today() + timedelta(days=2), start_time=time(9), end_time=time(10))
    cars = []
    for n in range(2):
        user = User(full_name="Race", email=f"{tag}{n}@example.com", phone="1", address="x", password_hash="x")
        cars.append(Vehicle(owner=user, brand="A", model="B", year=2020, mileage=1, registration_number=f"{tag}{n}",
                            fuel_type="Petrol", transmission="Auto", category="Sedan", driving_pattern="City"))
    db.session.add_all([package, slot, *cars]); db.session.commit()
    jobs = [(c.user_id, c.id, package.id, center.id, slot.id, str(slot.slot_date)) for c in cars]
def run(job):
    with app.app_context():
        return create_booking(*job)[1]
with ThreadPoolExecutor(2) as pool:
    errors = list(pool.map(run, jobs))
print("PASS" if errors.count(None) == 1 else "FAIL", errors)
