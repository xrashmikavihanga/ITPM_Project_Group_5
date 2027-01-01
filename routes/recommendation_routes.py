from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from ai.recommendation_service import recommend
from extensions import db
from models import Vehicle, Recommendation
from routes.customer_routes import customer_required
bp = Blueprint("recommendations", __name__)

@bp.route("/recommendations", methods=["GET", "POST"])
@customer_required
def index():
    mine = Vehicle.query.filter_by(user_id=current_user.id, is_active=True)
    chosen = request.args.get("vehicle", type=int)
    vehicle = mine.filter_by(id=chosen).first_or_404() if chosen else mine.first()
    results, history, model_used = recommend(vehicle) if vehicle else ([], [], False)
    if request.method == "POST" and vehicle:
        for r in results:
            values = dict(vehicle_id=vehicle.id, package_id=r["package"].id, priority=r["priority"], reason=r["reason"])
            if not Recommendation.query.filter_by(**values).first():
                db.session.add(Recommendation(confidence=r["confidence"], **values))
        db.session.commit()
        flash("Saved to your dashboard.", "success")
        return redirect(url_for(".index", vehicle=vehicle.id))
    return render_template("customer/ai_recommendations.html", vehicles=mine.all(), vehicle=vehicle,
                           results=results, history=history, model_used=model_used)
