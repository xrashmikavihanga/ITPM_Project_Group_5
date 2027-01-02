"""Rules decide what is potentially due. The model only helps rank those results."""
from datetime import date
from ai.recommendation_model import SERVICES, ENGINE_ONLY, load_model, predict
from models import ServicePackage, ServiceRecord

DUE_SOON, OVERDUE = 0.85, 1.25  # configurable fractions of an interval

def recommend(vehicle, model=None, today=None):
    today, model = today or date.today(), model or load_model()
    history = (ServiceRecord.query.filter_by(vehicle_id=vehicle.id)
               .order_by(ServiceRecord.service_date.desc(), ServiceRecord.mileage.desc()).all())
    age = max(today.year - vehicle.year, 0)
    months_from = lambda record: (today - record.service_date).days / 30.44
    last = history[0] if history else None
    probabilities = predict(model, dict(
        mileage=vehicle.mileage, vehicle_age=age, driving_pattern=vehicle.driving_pattern,
        fuel_type=vehicle.fuel_type, previous_category=last.package.name if last else "None",
        km_since_service=max(vehicle.mileage - last.mileage, 0) if last else vehicle.mileage,
        months_since_service=months_from(last) if last else age * 12))
    results = []
    for package in ServicePackage.query.filter(ServicePackage.name.in_(SERVICES), ServicePackage.is_active).all():
        rule = package.rule
        if not rule or (vehicle.fuel_type == "Electric" and package.name in ENGINE_ONLY):
            continue
        record = next((r for r in history if r.package_id == package.id), None)
        km = max(vehicle.mileage - record.mileage, 0) if record else vehicle.mileage
        months = months_from(record) if record else age * 12
        ratio = max(km / max(rule.interval_km, 1), months / max(rule.interval_months, 1))
        if ratio < DUE_SOON:
            continue
        confidence = probabilities.get(package.name) or None
        priority = "Low" if ratio < 1 else "High" if ratio >= OVERDUE or (confidence or 0) >= 0.5 else "Medium"
        since = "since it was last recorded" if record else "with no record of this service here, counted from new"
        reason = (f"{'Potentially due' if ratio >= 1 else 'Due soon'}: about {km:,} km and {months:.0f} months "
                  f"{since}. Configured interval: {rule.interval_km:,} km or {rule.interval_months} months.")
        results.append(dict(package=package, priority=priority, reason=reason, confidence=confidence, ratio=ratio))
    order = {"High": 0, "Medium": 1, "Low": 2}
    results.sort(key=lambda r: (order[r["priority"]], -(r["confidence"] or 0), -r["ratio"]))
    return results, history, bool(probabilities)
