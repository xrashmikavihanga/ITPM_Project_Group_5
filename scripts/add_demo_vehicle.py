"""Adds a SAMPLE vehicle to a registered customer: python scripts/add_demo_vehicle.py you@example.com"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from app import create_app
from extensions import db
from models import User, Vehicle
with create_app().app_context():
    user = User.query.filter_by(email=sys.argv[-1].lower(), role="customer").first() or sys.exit("Customer not found.")
    plate = f"DEMO-{user.id}"
    if not Vehicle.query.filter_by(registration_number=plate).first():
        db.session.add(Vehicle(owner=user, brand="Sample", model="Sedan", year=2019, mileage=62000, registration_number=plate,
                               fuel_type="Petrol", transmission="Automatic", category="Sedan", driving_pattern="City"))
        db.session.commit()
    print("Sample vehicle ready.")
