import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from getpass import getpass
from datetime import date, time, timedelta
from app import create_app
from extensions import db
from models import User, ServicePackage, ServiceCenter, ServiceRule, TimeSlot
with create_app().app_context():
    email = input("Admin email: ").strip().lower()
    if not User.query.filter_by(email=email).first():
        pw = getpass("Admin password (8+ characters): ")
        if len(pw) < 8: sys.exit("Password too short.")
        admin = User(full_name="Demo Admin", email=email, phone="0000000000", address="-", role="admin")
        admin.set_password(pw); db.session.add(admin)
    # Demo prices and intervals: placeholders, not manufacturer specifications.
    packages = [("Engine Oil Change", 8500, 45, 5000, 6), ("Oil Filter Replacement", 2500, 20, 5000, 6),
        ("Air Filter Replacement", 3500, 20, 15000, 12), ("Tire Rotation", 3000, 30, 10000, 6),
        ("Brake Inspection", 4000, 45, 10000, 12), ("Battery Inspection", 1500, 20, 10000, 12),
        ("Full Vehicle Inspection", 12000, 120, 20000, 12), ("Engine Tune-Up", 15000, 120, 30000, 24),
        ("Transmission Inspection", 6000, 60, 40000, 24), ("Coolant Replacement", 5000, 45, 40000, 24),
        ("Coolant Inspection", 1500, 20, 20000, 12)]
    for name, price, mins, km, months in packages:
        package = ServicePackage.query.filter_by(name=name).first()
        if not package:
            package = ServicePackage(name=name, description=f"Demo package: {name}", price=price, duration_minutes=mins)
            db.session.add(package)
        if not package.included:
            package.included = f"{name}\nVisual safety check\nFinal quality check"
        if not package.rule:
            package.rule = ServiceRule(interval_km=km, interval_months=months)
    center = ServiceCenter.query.filter_by(name="Demo Service Center").first()
    if not center:
        center = ServiceCenter(name="Demo Service Center", address="Sample address", phone="0000000000")
        db.session.add(center)
    db.session.flush()
    for offset in range(1, 8):
        day = date.today() + timedelta(days=offset)
        for hour in (9, 11, 14):
            if not TimeSlot.query.filter_by(center_id=center.id, slot_date=day, start_time=time(hour)).first():
                db.session.add(TimeSlot(center=center, slot_date=day, start_time=time(hour), end_time=time(hour + 2)))
    db.session.commit()
    print("Seeded.")
